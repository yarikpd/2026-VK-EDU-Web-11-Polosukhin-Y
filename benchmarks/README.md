# ДЗ6: нагрузочное тестирование

Запустите проект: `docker compose up -d --build`.
Проверьте конфигурацию: `docker compose exec askvk_nginx nginx -t`.

Выполните с хоста (нужны Python 3 и ApacheBench — `ab`):

```sh
python3 benchmarks/run.py
```

Скрипт проверяет одинаковость документов, gzip, браузерное кеширование,
MISS/HIT proxy_cache, выполняет пять сценариев по три раза и сохраняет
необработанный вывод ab и отчёт с коэффициентами ускорения в
`benchmarks/results/<timestamp>/`. Для короткой проверки: `python3 benchmarks/run.py -n 100 -c 5 -r 1`.

Все измерения выполняются над одним и тем же HTML-документом:
Nginx читает его из собранной статики, Gunicorn читает тот же файл или
генерирует идентичный документ при каждом запросе. Кеш включён только
на публичном синтетическом endpoint; страницы Django не кешируются.

| Сценарий | URL |
|---|---|
| Nginx Static | http://localhost/sample.html |
| Gunicorn Static | http://localhost:8081/benchmark/static |
| Gunicorn Dynamic | http://localhost:8081/benchmark/dynamic |
| Nginx Proxy | http://localhost/benchmark/dynamic |
| Nginx Cache | http://localhost/benchmark/cached |

Коэффициенты: RPS(Nginx Static)/RPS(Gunicorn Static),
RPS(Nginx Static)/RPS(Gunicorn Dynamic), RPS(Nginx Cache)/RPS(Nginx Proxy).

Результаты должны быть получены реальным запуском, а не оценками.
