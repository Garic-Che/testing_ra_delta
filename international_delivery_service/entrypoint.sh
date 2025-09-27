#!/bin/sh

# Ждем 60 секунд, чтобы база данных успела запуститься после healthcheck (баг)
sleep 60
#alembic revision --autogenerate -m "initial"
alembic upgrade head

uvicorn main:app --host $DELIVERY_SERVICE_HOST --port $DELIVERY_SERVICE_PORT --reload

exec "$@"