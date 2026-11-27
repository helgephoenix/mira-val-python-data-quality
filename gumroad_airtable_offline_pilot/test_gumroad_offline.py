import tempfile, unittest
from pathlib import Path
from gumroad_offline import validate,open_ledger,record_event,pending_count,flush

SALE=dict(resource_name="sale",sale_id="SYN-01",email="Buyer@example.invalid",price="1999",currency="usd")
REFUND={**SALE,"resource_name":"refund"}

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.p=Path(self.t.name)/"ledger.sqlite3"
        self.db=open_ledger(self.p)
    def tearDown(self):
        self.db.close()
        self.t.cleanup()
    def test_sale_normalizes(self):
        self.assertEqual(validate(SALE)["email"],"buyer@example.invalid")
    def test_no_sale_id(self):
        with self.assertRaises(ValueError):validate({**SALE,"sale_id":""})
    def test_unknown_event(self):
        with self.assertRaises(ValueError):validate({**SALE,"resource_name":"subscription"})
    def test_decimal_price_rejected(self):
        with self.assertRaises(ValueError):validate({**SALE,"price":"12.34"})
    def test_no_email_sale_rejected(self):
        with self.assertRaises(ValueError):validate({**SALE,"email":""})
    def test_sale_currency_upper(self):
        self.assertEqual(validate(SALE)["currency"],"USD")
    def test_duplicate_delivery_not_queued(self):
        self.assertTrue(record_event(self.db,SALE))
        self.assertFalse(record_event(self.db,SALE))
        self.assertEqual(pending_count(self.db),1)
    def test_flush_once(self):
        record_event(self.db,SALE);out=[]
        self.assertEqual(flush(self.db,out.append),1)
        self.assertEqual(flush(self.db,out.append),0)
        self.assertEqual(len(out),1)
    def test_airtable_payload_merges_by_sale_key(self):
        record_event(self.db,SALE);out=[]
        flush(self.db,out.append)
        self.assertEqual(out[0]["performUpsert"]["fieldsToMergeOn"],["SaleKey"])
        self.assertEqual(out[0]["records"][0]["fields"]["SaleKey"],"SYN-01")
    def test_exception_keeps_event_pending(self):
        record_event(self.db,SALE)
        def failed(_):raise RuntimeError("synthetic network failure")
        with self.assertRaises(RuntimeError):flush(self.db,failed)
        self.assertEqual(pending_count(self.db),1)
        self.assertEqual(flush(self.db,lambda _:None),1)
    def test_refund_updates_same_key(self):
        record_event(self.db,SALE);out=[]
        flush(self.db,out.append)
        record_event(self.db,REFUND);flush(self.db,out.append)
        self.assertEqual([x["records"][0]["fields"]["Status"] for x in out],["paid","refunded"])
    def test_out_of_order_refund_remains_refunded(self):
        record_event(self.db,REFUND);out=[]
        flush(self.db,out.append)
        record_event(self.db,SALE);flush(self.db,out.append)
        self.assertEqual([x["records"][0]["fields"]["Status"] for x in out],["refunded","refunded"])
    def test_duplicate_refund_ignored(self):
        self.assertTrue(record_event(self.db,REFUND))
        self.assertFalse(record_event(self.db,REFUND))
    def test_pending_survives_restart(self):
        record_event(self.db,SALE)
        self.db.close();self.db=open_ledger(self.p)
        self.assertEqual(pending_count(self.db),1)
    def test_incomplete_refund_still_pending(self):
        record_event(self.db,dict(resource_name="refund",sale_id="UNKNOWN"))
        with self.assertRaises(ValueError):flush(self.db,lambda _:None)
        self.assertEqual(pending_count(self.db),1)

if __name__=="__main__":unittest.main()
