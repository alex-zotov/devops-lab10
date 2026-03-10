## DevOps зима 2026
## Лаб10: Дополнительные инструменты для k8s

## Helm
![helm-release](./pic/helm-release.png)

- Chart:
is a Helm package. It contains all of the resource definitions necessary to run an application, tool, or service inside of a Kubernetes
cluster. Think of it like the Kubernetes equivalent of a Homebrew formula, an Apt dpkg, or a Yum RPM file.
It is the name of your chart in case it has been pulled and untarred.
It is <repo_name>/<chart_name> in case the repository has been added but chart not pulled.
It is the URL/Absolute path to the chart.
- Release:
is an instance of a chart running in a Kubernetes cluster. One chart can often be installed many times into the same cluster. And
each time it is installed, a new release is created. Consider a MySQL chart. If you want two databases running in your cluster, you
can install that chart twice. Each one will have its own release, which will in turn have its own release name.
- Revision:
Is the value from the Helm history command
- Repository:
is the place where charts can be collected and shared. It's like Perl's CPAN, but for Kubernetes packages. E.g. artifacthub.io

### Задачи:
Для лабы docker-compose
1. Из проекта prometheus-grafana создаём helm-chart и развёртываем в k8s
2. Из проекта flask-app создаём prod и dev окружения через kustomize

### Удалим старые ресурсы из кластера
```
minkube start / stop
kubectl get deployments
kubectl delete all --all
```
![kubectl-delete-all](./pic/kubectl-delete-all.png)

### Установка Helm
[From Apt (Debian/Ubuntu)](https://helm.sh/docs/intro/install/#from-apt-debianubuntu)
```
sudo apt-get install curl gpg apt-transport-https --yes

curl -fsSL https://packages.buildkite.com/helm-linux/helm-debian/gpgkey | gpg --dearmor | sudo tee /usr/share/keyrings/helm.gpg > /dev/null

echo "deb [signed-by=/usr/share/keyrings/helm.gpg] https://packages.buildkite.com/helm-linux/helm-debian/any/ any main" | sudo tee /etc/apt/sources.list.d/helm-stable-debian.list

sudo apt-get update
sudo apt-get install helm
```

### Чарт можно создавать с нуля
```
helm create PromGrafana
tree
```
![prom-grafana-tree](./pic/prom-grafana-tree.png)

### Kompose 
Конвертор compose манифестов в альтернативные форматы  
[Binary installation](https://github.com/kubernetes/kompose?tab=readme-ov-file#binary-installation)
```
# Linux
curl -L https://github.com/kubernetes/kompose/releases/download/v1.38.0/kompose-linux-amd64 -o kompose

chmod +x kompose
sudo mv ./kompose /usr/local/bin/kompose
```

Конвертируем compose манифест в k8s ресурсы
```
cd graf
kompose convert
```
![kompose-convert](./pic/kompose-convert.png)
![kompose-convert-ls](./pic/kompose-convert-ls.png)

А если нужен helm chart
```
kompose convert --chart
```
![kompose-create-chart](./pic/kompose-create-chart.png)

после этого настройки лежат в [grafana-cm0-configmap.yaml](./graf/promgra/templates/grafana-cm0-configmap.yaml) и [prometheus-cm0-configmap.yaml](./graf/prometheus-cm0-configmap.yaml)

Добавим тип сервиса LoadBalancer в [grafana-service.yaml](./graf/promgra/templates/grafana-service.yaml)

Поправить название чарта в файле [Chart.yaml](./graf/promgra/Chart.yaml) (name: promgra)  
И переименовать весь каталог из compose в promgra

Чарт можно упаковать для удобства
```
helm package promgra
```
![helm-package](./pic/helm-package.png)

### Устанавливаем релиз с именем «promgra»
```
helm install promgra ./promgra-0.0.1.tgz
```
![helm-install-promgra](./pic/helm-install-promgra.png)

в новом окне запускаем тунель
```
minikube tunnel
```

смотрим сервисы
```
kubectl get deployments
kubectl get services
```
![kubectl-get-sevices](./pic/kubectl-get-sevices.png)

проверяем
![browse-grafana](./pic/browse-grafana.png)

### Templates/Values
All template files are stored in a chart's templates/ folder. When Helm renders the charts, it will pass every file in that directory
through the template engine.
Values for the templates are supplied two ways:
- Chart developers may supply a file called values.yaml inside of a chart. This file can contain default values.
- Chart users may supply a YAML file that contains values. This can be provided on the command line with helm install.
When a user supplies custom values, these values will override the values in the chart's values.yaml file.

Добавим values к чарту файлы в папке templates ([grafana-service.yaml](./graf/promgra/templates/grafana-service.yaml), [grafana-deployment.yaml](./graf/promgra/templates/grafana-deployment.yaml))  
Cоздадим [values.yaml](./graf/promgra/values.yaml)  
То, что в чарте {{}} будет рендерится из values.yaml

Проверяем, что значения подставляются при рендеринге
```
helm show values ./promgra
helm template promgra ./promgra/
```
![hi-grafana](./pic/hi-grafana.png)

Производим апгрейд релиза с новыми значениями  
Для примера – переопределим порт при апгрейде на 3456
```
helm upgrade promgra ./promgra --set EXTERNAL_PORT=3456
```
![helm-upgrade](./pic/helm-upgrade.png)

проверяем что grafana теперь на порту 3456
![browse-grafana-1](./pic/browse-grafana-1.png)

### Пример
Вы установили чарт, и требуется поправить values, но файла values.yaml нет.  
Как выкачать values из работающего релиза, подредактировать и залить обратно
```
helm get values --all prometheus -n monitoring > values.yaml

nano values.yaml

helm upgrade --install prometheus prometheus-community/prometheus --namespace monitoring -f values.yaml
```

### Демонтаж релиза
```
helm uninstall promgra
```

## kubectl kustomize

**Helm** – шаблонизируем манифесты, выносим параметры в Values  
**Kustomize** – переопределяем параметры готовых манифестов через патчи (overlays)

### Задача: 
из одного базового проекта (flask-redis) развернуть две
инсталляции в прод и дев окружения
с кастомизированными параметрами (Kustomize)

### Создаём ресурсы k8s
```
cd ./app/base
kompose convert
```

### Пример кастомизации
создаём [kustomization.yaml](./app/base/kustomization.yaml). Это базовая кастомизация, которая будет применена ко
всем ресурсам всех окружений (раздел resources:)

Проверяем (без развертывания в кластер)
```
cd ..
kubectl kustomize ./base
```
во все разделы labels была добавлена пара app: devops-course-2025   
![kustomize-base](./pic/kustomize-base.png)

### Пример:
рядом с директорией base создаём директории prod и dev  
![kustomize-direcories](./pic/kustomize-direcories.png)

Две дополнительных overlay-кастомизации поверх base
- для dev ([./dev/kustomization.yaml](./app/dev/kustomization.yaml)). Для всех ресурсов директории ../base
поверх основной кастомизации в разделе labels: будет добавлена пара environment: dev
- для prod окружения ([./prod/kustomization.yaml](./app/prod/kustomization.yaml)). Для всех ресурсов директории ../base
поверх основной кастомизации в разделе labels: будет добавлена пара environment: prod

проверяем без применения в кластер
```
kubectl kustomize dev
```
![kustomize-dev](./pic/kustomize-dev.png)

```
kubectl kustomize prod
```
![kustomize-prod](./pic/kustomize-prod.png)

### Кастомизация со ссылкой на патч (json слияние)
patch раздела patches магифеста [./dev/kustomization.yaml](./app/dev/kustomization.yaml) ссылается на [./dev/service-patch.yaml](./app/dev/service-patch.yaml)

#### Поймал проблему
name особенный атрибут - по нему происходит слияние в листе,
если использовать слияние файлами  

**необъяснимый баг**
- name: "8000" - так json слияние завершается с ошибкой  
- name: 8000 - работает, но здесь 8000 - это число
- рекомендуют name: port-8080 или flask-port

проверяем без применения в кластер
```
kubectl kustomize dev
```
![kustomize-dev-port](./pic/kustomize-dev-port.png)

#### Готовим образы контейнеров и делаем их доступными в кластере k8s

Производим сборку образа из исходников прямо внутри minikube
```
minikube image build -t web ./base/app/
```
Загружаем готовый образ redis внутрь кластера
```
minikube image load redis:alpine
```
Проверяем, что образы стали доступны внутри кластера
```
minikube image ls
```

в манифест [./app/base/web-deployment.yaml](./app/base/web-deployment.yaml) добавил строчку imagePullPolicy: Never  
т.к. у нас в манифесте image: web:latest и если этого не сделать, то kube пытается загружать каждый раз образ заново. Это видимо локальный репозиторий образов нужен

#### Применяем в кластер манифесты c dev кастомизацией
```
kubectl apply -k ./dev/
```
![kubectl-apply-dev](./pic/kubectl-apply-dev.png)

#### Применяем в кластер манифесты c prod кастомизацией
```
kubectl apply -k ./prod/
```
![kubectl-apply-prod](./pic/kubectl-apply-prod.png)
```
kubectl get pods
```
![kubectl-get-pods](./pic/kubectl-get-pods.png)

### Кастомизация куском манифеста

увеличиваем количество реплик web в проде до 2

patch раздела patches магифеста [./prod/kustomization.yaml](./app/prod/kustomization.yaml) ссылается на [./prod/deployment-patch.yaml](./app/prod/deployment-patch.yaml)

проверяем
```
kubectl kustomize prod
```

применяем
```
kubectl apply -k prod
```
![kubectl-apply-prod2](./pic/kubectl-apply-prod2.png)

### web сервис пока не доступен извне k8s
```
kubectl get services
```
![kubectl-get-services1](./pic/kubectl-get-services1.png)

Добавил type: LoadBalancer в манифест 
[./base/web-service.yaml](./app/base/web-service.yaml)

применил манифесты в kuber
```
kubectl apply -k dev
kubectl apply -k prod
kubectl get services
```
![kubectl-get-services2](./pic/kubectl-get-services2.png)

### Запускаем туннель чтобы проверить
в отдельном окне
```
minikube tunnel
```

промеряем доступность web сервиса
```
kubectl get services
```
![kubectl-get-services3](./pic/kubectl-get-services3.png)

не смогли содинится с redis
![connection-error](./pic/connection-error.png)

В приложении захардкожено имя redis сервера, а мы кастомизируем имена
![kubectl-kustomize-dev-redis](./pic/kubectl-kustomize-dev-redis.png)

#### Решение
вынести имя сервера в переменную окружения и кастомизировать её

Правим [app.py](./app/base/app/app.py)
```
import os
DB_HOST = os.getenv('REDIS_HOST', 'redis')
MY_ENV = os.getenv('ENV', 'unknown')
```

добавляем список env: в deployment манифеcты патчей [prod/deployment-patch.yaml](./app/prod/deployment-patch.yaml) и [dev/deployment-patch.yaml](./app/dev/deployment-patch.yaml)

Пересобираем образ
```
minikube image build -t web ./base/app/
```

Переприменить кастомизации в кластер или провести rolling update
```
kubectl apply -k dev
kubectl apply -k prod
kubectl get services
kubectl get pods
```

#### забыл про service для redis
добавил service манифест [./base/redis-service.yaml](./app/base/redis-service.yaml)  

```
kubectl apply -k dev
kubectl apply -k prod
kubectl get services
```
![kubectl-get-services](./pic/kubectl-get-services.png)

```
curl 10.100.162.151:8000
curl 10.100.110.162:54321
```
![curl-final](./pic/curl-final.png)