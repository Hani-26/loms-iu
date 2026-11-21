"""Keep page requests and health checks available during report rendering."""

workers = 1
worker_class = "gthread"
threads = 4
timeout = 120
accesslog = "-"
