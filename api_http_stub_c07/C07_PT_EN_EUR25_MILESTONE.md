# C07 — proposta de diagnóstico / diagnostic milestone (€25)

**NÃO ENVIADA — UNSENT.** Projeto público Freelancer [#40852408](https://www.freelancer.com/projects/api-developmet/Suporte-Troubleshooting-Reativar-APIs.html). Orçamento registado na verificação A17: **€8–30**. Direito de licitar, contrato, pagamento e estado atual **não confirmados**. Apenas a equipa Acer RIGHT pode verificar elegibilidade e eventualmente comunicar com o comprador. Nenhuma mensagem foi enviada.

| Português (PT) | English (EN) |
|---|---|
| **Objetivo:** diagnosticar, somente em leitura, falhas de **até duas APIs Python existentes** num servidor Windows autorizado pelo comprador. | **Objective:** read-only diagnosis of failures in **up to two existing buyer-authorized Python APIs** on a local Windows server. |
| **Preço/limite proposto:** **€25 fixos**, até **90 minutos** de análise de metadados; prazo a acordar após acesso permitido. | **Indicative price/cap:** **€25 fixed**, up to **90 minutes** of metadata review; schedule agreed after authorized access. |
| **Aceitação 1 — entrada:** confirmar titularidade, dois identificadores de teste, permissões, respostas de erro anonimizadas e ambientes não produtivos; sem chaves ou logs privados em propostas. | **Acceptance 1 — input:** verify ownership, two test-only IDs, permission, sanitized error codes and nonproduction scope; no secrets or personal logs in proposals. |
| **Aceitação 2 — evidência:** entregar tabela reproduzível por API com estados HTTP/timeout, limite de tentativas, cabeçalhos mascarados e checksum da evidência; separar simulações de observações autorizadas. | **Acceptance 2 — evidence:** deliver per-API reproducible HTTP/timeout findings, bounded attempt trace, masked headers and evidence SHA-256; distinguish simulations from permitted observations. |
| **Aceitação 3 — entrega:** hipóteses ou estado DESCONHECIDO, passos seguros de verificação, prioridades e plano de reversão sugerido; **zero alterações** no servidor neste marco. | **Acceptance 3 — delivery:** confirmed observations vs hypotheses/UNKNOWN, prioritized safe checks and suggested rollback steps; **zero server changes** in this milestone. |
| **Pagamento:** só iniciar após critérios e permissões escritos e marco financiado ou acordo de pagamento seguro da plataforma. | **Payment:** start only after written criteria/permission and a funded platform milestone or mutually agreed protected arrangement. |
| **Sem garantia:** esta etapa **não garante reativação**, correção da causa-raiz, ausência de falhas ou disponibilidade. | **No guarantee:** this stage **does not guarantee restoration**, root-cause repair, freedom from defects or uptime. |
| **Exclusões:** reiniciar serviços, modificar firewall, instalar pacotes, alterar produção, testes com dados reais, desenvolvimento de novas APIs e chamadas pagas. | **Excluded:** restarts, firewall changes, package installation, production edits, real customer-data tests, building new APIs and paid API requests. |

**Demonstração atual / Current demonstration:** [C07 synthetic in-memory HTTP stub](README.md) produces 503→200 `SIMULATED_RECOVERY_AFTER_RETRY` and 401→`AUTH_HOLD_NO_RETRY`. This is not an authorized buyer test or real API recovery. A separate approval and appropriate environment would be required for any actual buyer-owned test-only checks.

**Condição comercial / Commercial state:** orçamento não adjudicado / unawarded listing; **HOLD**, no bid, no client work, no paid milestone and no buyer contact.
