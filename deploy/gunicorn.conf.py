# Settings for Gunicorn, the program that runs the app on the server.
# Nginx sits in front of it and passes visitors in.

bind = "127.0.0.1:8000"

# One worker process. Recent searches and the rate limits are kept in the
# app's memory, so every visitor must reach the same process.
# Threads let it serve several visitors at the same time.
workers = 1
threads = 8

# Amadeus can take a while to answer a search.
timeout = 60

accesslog = "-"
errorlog = "-"
