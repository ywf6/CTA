# Cloud Native E-Commerce Platform

基于云原生技术构建的微服务电商平台，展示了微服务架构、容器编排和 DevOps 实践。

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-green.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-20.10%2B-blue.svg)](https://www.docker.com/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-1.24%2B-blue.svg)](https://kubernetes.io/)

## 技术栈

- **语言**: Python 3.11+
- **框架**: FastAPI
- **数据库**: PostgreSQL, Redis
- **容器**: Docker, Docker Compose
- **编排**: Kubernetes (K8s)
- **CI/CD**: GitHub Actions
- **认证**: JWT
- **密码哈希**: Argon2

## 架构设计

```
                    ┌─────────────────────────────────────┐
                    │            API Gateway              │
                    │           (gateway-service)         │
                    │         http://localhost:8000       │
                    └───────────────┬─────────────────────┘
                                    │
            ┌───────────────────────┼───────────────────────┐
            │                       │                       │
            ▼                       ▼                       ▼
   ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
   │   User Service  │    │  Product Service│    │   Order Service │
   │  (user-service) │    │(product-service)│    │ (order-service) │
   │   localhost:8001│    │  localhost:8002 │    │   localhost:8003│
   └────────┬────────┘    └────────┬────────┘    └────────┬────────┘
            │                      │                      │
            ▼                      ▼                      ▼
   ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
   │   PostgreSQL    │    │   PostgreSQL    │    │   PostgreSQL    │
   │   (users-db)    │    │ (products-db)   │    │   (orders-db)   │
   └─────────────────┘    └─────────────────┘    └────────┬────────┘
                                                          │
                                                          ▼
                                                   ┌─────────────────┐
                                                   │     Redis       │
                                                   │  (cache-queue)  │
                                                   └─────────────────┘
```

## 服务说明

| 服务 | 端口 | 功能 |
|------|------|------|
| api-gateway | 8000 | API网关，统一入口，聚合文档 |
| user-service | 8001 | 用户管理（注册、登录、查询、更新、删除） |
| product-service | 8002 | 商品管理（CRUD、库存查询） |
| order-service | 8003 | 订单管理（创建、查询、状态更新、Redis缓存） |

## 快速开始

### 环境要求

- Docker >= 20.10
- Docker Compose >= 2.0

### 启动服务

```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 停止并删除数据卷
docker-compose down -v
```

### 访问服务

| 服务 | 地址 |
|------|------|
| API网关 | http://localhost:8000 |
| Swagger文档 | http://localhost:8000/docs |
| Redoc文档 | http://localhost:8000/redoc |
| 健康检查 | http://localhost:8000/health |

### API端点

**用户服务**

| 方法 | 端点 | 描述 |
|------|------|------|
| POST | /api/users/register | 用户注册 |
| POST | /token | 用户登录（获取JWT） |
| GET | /api/users | 获取用户列表 |
| GET | /api/users/me | 获取当前用户信息 |
| GET | /api/users/{user_id} | 获取用户详情 |
| PUT | /api/users/{user_id} | 更新用户信息 |
| DELETE | /api/users/{user_id} | 删除用户 |

**商品服务**

| 方法 | 端点 | 描述 |
|------|------|------|
| POST | /api/products | 创建商品 |
| GET | /api/products | 获取商品列表 |
| GET | /api/products/{product_id} | 获取商品详情 |
| PUT | /api/products/{product_id} | 更新商品 |
| DELETE | /api/products/{product_id} | 删除商品 |
| GET | /api/products/{product_id}/stock | 查询库存 |

**订单服务**

| 方法 | 端点 | 描述 |
|------|------|------|
| POST | /api/orders | 创建订单 |
| GET | /api/orders | 获取订单列表 |
| GET | /api/orders/{order_id} | 获取订单详情（带Redis缓存） |
| GET | /api/orders/user/{user_id} | 获取用户订单 |
| PUT | /api/orders/{order_id}/status | 更新订单状态 |

### API测试示例

```bash
# 用户注册
curl -X POST http://localhost:8000/api/users/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","email":"test@example.com","password":"password123"}'

# 用户登录
curl -X POST http://localhost:8000/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=testuser&password=password123"

# 创建商品
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{"name":"iPhone 15","description":"Latest iPhone","price":8999,"stock":100}'

# 创建订单
curl -X POST http://localhost:8000/api/orders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"user_id":1,"product_id":1,"quantity":1}'
```

## Kubernetes部署

```bash
# 部署到Kubernetes
kubectl apply -f k8s/

# 查看部署状态
kubectl get pods
kubectl get services

# 查看日志
kubectl logs -l app=api-gateway

# 删除部署
kubectl delete -f k8s/
```

## CI/CD

项目使用 GitHub Actions 进行持续集成和持续部署：

- **触发条件**: 代码推送到 `main` 分支或创建 Pull Request
- **工作流程**:
  1. 代码检查 (flake8)
  2. 单元测试
  3. Docker镜像构建
  4. 镜像推送到 Docker Hub

## 项目结构

```
CTA/
├── .github/
│   └── workflows/
│       └── ci-cd.yml          # GitHub Actions配置
├── api-gateway/               # API网关服务
│   ├── Dockerfile
│   ├── main.py
│   └── requirements.txt
├── user-service/              # 用户服务
│   ├── Dockerfile
│   ├── main.py
│   ├── models.py              # 数据模型
│   ├── database.py            # 数据库连接
│   └── requirements.txt
├── product-service/           # 商品服务
│   ├── Dockerfile
│   ├── main.py
│   ├── models.py
│   ├── database.py
│   └── requirements.txt
├── order-service/             # 订单服务
│   ├── Dockerfile
│   ├── main.py
│   ├── models.py
│   ├── database.py
│   └── requirements.txt
├── k8s/                       # Kubernetes配置
│   ├── api-gateway-deployment.yaml
│   ├── user-service-deployment.yaml
│   ├── product-service-deployment.yaml
│   ├── order-service-deployment.yaml
│   └── postgres-redis.yaml
├── docker-compose.yml         # Docker Compose配置
├── .gitignore
└── README.md
```

## 特性亮点

- **微服务架构**: 独立的用户、商品、订单服务，各自拥有独立数据库
- **API网关**: 统一入口，请求路由，聚合OpenAPI文档
- **容器化**: 所有服务容器化，支持快速部署和扩展
- **Redis缓存**: 订单查询使用Redis缓存，提升性能
- **JWT认证**: 无状态身份认证，支持水平扩展
- **Argon2密码哈希**: 安全的密码存储方案
- **CI/CD流水线**: 自动化测试、构建和部署

## 许可证

MIT License
