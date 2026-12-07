# Telegram e continuidade das verificações — 07/12/2026

A revisão detetou uma falha de comunicação Telegram e um intervalo posterior de verificações. Isso não prova que todos os atrasos tenham essa causa. A inspeção do código mostrou uma dependência evitável: a entrega de mensagens e leitura de comandos aconteciam antes da consulta ao mercado, pelo que uma falha da API Telegram podia impedir essa consulta.

As falhas identificadas como Telegram passam a ser registadas separadamente, permitindo continuar a consulta e atualização do ensaio. A fila não entregue é preservada. Se o envio inicial falhar, não é repetido imediatamente na mesma execução. A execução seguinte pode tentar a fila novamente; sem uma confirmação inequívoca do Telegram, não existe garantia de entrega exatamente uma vez. Alertas de entrada expirados continuam a ser descartados pela política existente.

Falhas de persistência/API GitHub continuam a interromper a execução: não são tratadas como falhas Telegram. O estado mantém um diagnóstico próprio de comunicação e o comando `/estado` apresenta esse diagnóstico e o número de mensagens pendentes. Uma execução pode terminar com a consulta ao mercado concluída e comunicação degradada; sucesso no GitHub não prova entrega de notificações.

Não há mudanças nos saldos, custos, estratégias ou resultados anteriores. O bot não consegue entregar alertas durante indisponibilidade do Telegram, não protege automaticamente posições com dinheiro real e não vende.
