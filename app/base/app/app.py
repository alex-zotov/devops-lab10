'''
веб-приложение со счетчиком входов
'''

import redis
from flask import Flask, make_response
import socket

import os
DB_HOST = os.getenv('REDIS_HOST', 'redis')
MY_ENV = os.getenv('ENV', 'unknown')

app = Flask(__name__)
# redis dns имя соседнего контейнера с БД
cache = redis.Redis(host=DB_HOST, port=6379)


def get_hit_count() -> int:
    '''
    при обращении Prometheus счётчик не растёт
    '''
    return int(cache.get('hits') or 0)


def incr_hit_count():
    '''
    количество посещений храним в редис
    при обращении к корню увеличиваем счётчик
    '''
    return cache.incr('hits')


@app.route('/metrics')
def metrics():
    '''
    Endpoint для метрик Prometheus
    '''

    # Метрики в формате прометеуса, кавычки двойные
    # <metric_name>{<label-name>=”<label-value”>} <metric-value>
    metrics = f'''
# HELP view_count Flask-Redis-App visit counter
# TYPE view_count counter
view_count{{service="Flask-Redis-App"}} {get_hit_count()}
'''  # sic double quotes in label
    response = make_response(metrics, 200)

    # прометеус ожидает плейн текст
    response.mimetype = "text/plain"
    return response


@app.route('/')
def hello():
    '''
    Сраничка в корне приложения с количеством посещений
    '''
    count = incr_hit_count()
    return (f'Hello World! I have been seen {count} times.' +
            f' My name is: {socket.gethostname()}' +
            f' My env: {MY_ENV}\n'
            )
