# PA06 protocols

Итог: ../verification.json и local-gates.txt. Вся default последовательность,
с явным recovery marker: 52 PASS до offline + последний browser gate после
проверки source drift=[]; см. recovery.json. Нет исключения упавших гейтов.
browser.json + pa04/pa05-browser.json — последние
138 случаев. native.json и native-auth*.txt — действительные fresh PG suites;
native-internal.txt — отдельный дополнительный internal MONO proof.

jest-results.json — точная копия последнего полного корневого Jest report.
pgv1314/ — точная portable копия внешнего evidence из build_evidence в итоговом
verification.json. Абсолютный первоначальный путь сохранён как provenance;
после повторного полного local_gates verifier прочитает новый фактический путь.

red-* — ожидаемые RED TDD. layout-pre-final.txt и native-internal-first.txt —
промежуточные диагностические отказы; не итоговый GREEN. browser-second.txt и
build-web-first.txt — ранние успешные прогоны, окончательные результаты в
local-gates.txt/pgv1314/. Нет VM или production certification.
