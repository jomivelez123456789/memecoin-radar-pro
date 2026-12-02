# Fontes de risco e experiências de saída — 02/12/2026

## Alterações ativas

Novos candidatos que passam os filtros de mercado recebem consultas públicas GoPlus (Ethereum, Base, Solana) e, em Solana, um resumo RugCheck. A consulta é por contrato/rede, nunca por nome. Há um orçamento de seis pedidos por execução e cache limitada a 200 contratos. Respostas completas para os campos usados têm cache de uma hora; uma falha parcial volta a tentar após 15 minutos. Riscos explícitos de uma fonte não desaparecem só porque essa fonte falhou numa atualização. Sem orçamento, riscos conhecidos continuam a bloquear.

Novas calls são bloqueadas quando o fornecedor assinala restrições de compra/venda, poderes de pausar ou alterar saldos, certos poderes Solana de emissão/congelamento/fecho, taxas do token fora do modelo de custos, ou riscos classificados como `danger` pelo RugCheck. São critérios conservadores de triagem, não uma acusação de fraude. Podem excluir tokens legítimos e entradas vencedoras. Campos ausentes continuam desconhecidos; não se presume que o contrato seja seguro. Ausência de resposta não aumenta o score nem é usada como prova de segurança; os filtros de mercado podem continuar a emitir uma call com aviso explícito de verificação desconhecida.

As consultas não usam sessões, carteiras, contas novas, chaves ou pagamentos. Não transmitem posições nem saldos: apenas contratos já públicos. Os relatórios podem ser incompletos ou desatualizados e não simulam a ordem concreta do utilizador. Não substituem auditoria ou verificação de execução. `/seguranca` mostra acesso real, datas, limitações e riscos recebidos.

## Comparação de saídas sem reescrever o saldo

`/experiencias` compara três saídas, só nas entradas fictícias criadas depois desta publicação:

1. Referência: as regras atuais do ensaio.
2. Equilíbrio: após observar pelo menos +5% líquidos, sair numa observação posterior com retorno líquido igual ou inferior a zero.
3. Proteção de ganhos: após observar pelo menos +10% líquidos, sair se o retorno recuar pelo menos oito pontos percentuais desde o máximo observado.

Todas mantêm os stops, objetivos, riscos de mercado e prazo máximo da referência. Os preços são os efetivamente observados, incluindo saltos, com as mesmas taxas/desvios assumidos. O equilíbrio não promete uma saída exata a zero. Uma alternativa pode perder mais ou ganhar menos que a referência. Um resultado alternativo, depois de encerrado, não é reescrito.

Só se comparam entradas com as três saídas concluídas. Abertas não contam como vitórias. Intervalos sem cotação são apresentados. Não há reinvestimento em novas entradas substitutas, por isso o somatório é uma comparação de saídas condicionada às mesmas entradas e não uma carteira alternativa executável. Nenhuma alternativa substitui automaticamente o ensaio principal. Menos de 30 comparações é explicitamente insuficiente; mais de 30 também não prova lucro futuro, independência ou significância estatística. As regras e a versão `exit-protection-v1` são declaradas antes dos novos resultados.

## Fontes pesquisadas e limites

| Fonte | Utilização e acesso confirmado |
| --- | --- |
| [GoPlus EVM](https://docs.gopluslabs.io/reference/response-details) e [Solana](https://docs.gopluslabs.io/reference/response-detail-1) | Novo leitor de riscos. Teste público local devolveu campos interpretáveis nas três redes; cobertura no servidor deve ser consultada em `/seguranca`. [Limites publicados](https://docs.gopluslabs.io/reference/support): 30 pedidos/minuto; o bot limita a seis por execução. |
| [RugCheck](https://api.rugcheck.xyz/swagger/index.html) | Novo leitor do resumo público Solana. Teste local respondeu sem chave. Não se chama o endpoint bulk autenticado. |
| [DexScreener](https://docs.dexscreener.com/api/reference) | Cotações, transações, liquidez e descoberta já integradas. O acompanhamento preserva o pool original, incluindo identificadores de 32 bytes. Não fornece a execução real do utilizador. |
| [GeckoTerminal](https://apiguide.geckoterminal.com/) | Descoberta já integrada; falhas são registadas. Não se reconstrói um stop antigo com uma vela incompleta. |
| [Coinbase](https://docs.cdp.coinbase.com/exchange/reference/exchangerestapi_getproductstats) | Contexto BTC/ETH/SOL já integrado. Não determina sozinho entradas em memecoins. |
| [BCE](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) | Referência diária EUR/USD já integrada; não é preço de execução. |
| [YouTube](https://www.youtube.com/) | Títulos e links públicos de Coin Bureau/Benjamin Cowen; não vídeos, áudio ou comentários. Não são uma prova de rentabilidade dos canais. |
| [Redlisten](https://www.redlisten.com/docs) | Amostras limitadas de títulos Reddit, com datas e rejeição de fornecedores antigos; não todo o Reddit nem comentários. |
| [X](https://docs.x.com/x-api/getting-started/pricing) | Tentativa de ler texto público já existente; o servidor pode receber bloqueio. API paga não ativada. |
| [TikTok Research API](https://developers.tiktok.com/docs/en/research-api-faq/) | Acesso restrito por elegibilidade/aprovação. Tentativa de páginas públicas continua sem garantia de posts legíveis. Não ativada uma API de investigação. |
| [Meta Content Library](https://developers.facebook.com/docs/content-library-and-api/content-library-api/overview) | Acesso de investigação aprovado; não equivale a uma API livre para ler todo o Instagram. Não ativada. |
| [Honeypot.is](https://docs.honeypot.is/ishoneypot) | Investigada como possível corroboração EVM. Não integrada nesta versão; uma simulação de terceiro também não garante venda e pode falhar. |
| [DefiLlama](https://github.com/DefiLlama/api-docs/blob/main/llms-free.txt) | Contexto público DeFi investigado; não integrado porque TVL geral não demonstra vantagem nas calls de memecoins. |
| [CoinGecko](https://docs.coingecko.com/) | Histórico on-chain e planos Demo investigados; podem exigir conta/chave e têm limites. Não criada conta nem plano pago. |
| [CoinGlass](https://docs.coinglass.com/reference/getting-started-with-your-api) | Derivados/liquidações investigados. A documentação exige conta, plano e chave. Não ativado nem comprado. |
| [CryptoPanic](https://cryptopanic.com/developers/api/) | Agregação de notícias investigada. Requer registo e token; as fontes de notícias públicas já integradas continuam disponíveis. Não criada conta. |

Notícias Decrypt/Cointelegraph/CoinDesk e as fontes já existentes continuam com o estado real de acesso em `/noticias` e `/pesquisa`. Redes sociais são contexto não verificado, sem aumento automático do score. Nenhum conjunto destes serviços cobre toda a internet ou todos os mercados. Popularidade e opiniões de influenciadores não substituem dados verificáveis. A [ESMA](https://www.esma.europa.eu/sites/default/files/2025-10/Joint_ESAs_revised_warning_on_crypto-assets.pdf) alerta para promoção incentivada e informação enganosa nas redes sociais.

## Validação

Testes de contrato/rede exatos, respostas vazias, taxas e campos Solana, indisponibilidade, conservação de riscos de uma fonte quando outra responde, limites/cache, bloqueio de entrada na segunda confirmação, custos nas saídas alternativas, saída ao preço observado em saltos, preservação do saldo principal, resultados alternativos imutáveis e exclusão de entradas antigas. Os testes públicos locais são leituras; não alteram o histórico nem provam disponibilidade no servidor.
