# Implementation of Kong api-gateway in EKS

# Application Architecture – AWS EKS with Kong API Gateway

## 1. Architecture Overview

The application is deployed on Amazon EKS and uses AWS Application Load Balancer (ALB) as the external entry point. Kong acts as the API Gateway, managing API routing, authentication, and rate limiting.

The frontend is served using NGINX, while the backend microservices remain accessible only within the Kubernetes cluster.

### Architecture Diagram

```mermaid
flowchart TB
    U["User / Browser"]

    subgraph AWS["AWS Cloud"]
        ALB["AWS Application Load Balancer<br/>HTTPS / TLS Termination"]

        subgraph EKS["Amazon EKS Cluster"]
            subgraph NS["Application Namespace"]
                FE["Frontend Service<br/>NGINX :8080"]

                subgraph KONG["API Gateway"]
                    KP["Kong Proxy Service<br/>:8000"]
                    JWT["JWT Authentication<br/>Rate Limiting"]
                end

                AUTH["Auth Service<br/>:8000"]
                PROD["Products Service<br/>:8000"]
                ORD["Orders Service<br/>:8000"]
                KIT["Kitchen Service<br/>:8000"]
            end

            subgraph SYSTEM["kube-system"]
                LBC["AWS Load Balancer Controller"]
            end
        end
    end

    U -->|"HTTPS Request"| ALB
    ALB -->|"/ and /assets/*"| FE
    ALB -->|"/api/*"| KP

    KP --> JWT
    JWT --> AUTH
    JWT --> PROD
    JWT --> ORD
    JWT --> KIT

    LBC -.->|"Manages ALB, listeners,<br/>rules and target groups"| ALB
```

## 2. Component Responsibilities

| Component | Responsibility |
|---|---|
| AWS ALB | External entry point, HTTPS listener, TLS termination and path-based routing |
| AWS Load Balancer Controller | Creates and manages ALB resources based on Kubernetes Ingress or TargetGroupBinding |
| Frontend (NGINX) | Serves React static files and handles frontend routes |
| Kong API Gateway | API routing, JWT validation, rate limiting and API policies |
| Auth Service | User registration, login, credential validation and JWT generation |
| Products Service | Handles product-related APIs |
| Orders Service | Handles order-related APIs |
| Kitchen Service | Handles kitchen-related APIs |

## 3. Request Flow

### Frontend Request

1. User accesses the application through the ALB DNS name or configured application domain.
2. ALB receives the HTTPS request and terminates TLS.
3. Requests for `/` and `/assets/*` are forwarded to the frontend NGINX service.
4. NGINX serves the React application.

### Backend API Request

1. Frontend sends an API request using the same application domain, for example `/api/products`.
2. ALB identifies the `/api/*` path and forwards the request to the Kong Proxy service.
3. Kong applies the configured authentication and rate-limiting policies.
4. Kong forwards the request to the appropriate backend service.
5. The backend service processes the request and returns the response through Kong and ALB to the browser.

## 4. JWT Authentication Flow

JWT authentication is implemented using the Auth Service and Kong JWT plugin.

### Login Flow

1. User submits login credentials through the frontend.
2. Request reaches ALB and is forwarded to Kong.
3. Kong forwards the login request to the Auth Service without requiring an existing JWT.
4. Auth Service validates the user credentials.
5. After successful authentication, Auth Service generates a signed JWT and returns it to the frontend.

### Authenticated API Flow

1. Frontend sends subsequent API requests with the JWT in the Authorization header:

   `Authorization: Bearer <JWT_TOKEN>`

2. ALB forwards the request to Kong.
3. Kong validates the JWT signature and expiration using the configured JWT credentials.
4. If the token is valid, Kong forwards the request to the corresponding backend service.
5. If the token is invalid or expired, Kong rejects the request with HTTP 401.

**Important:** Kong validates JWT tokens; it does not generate them. Token generation is handled by the Auth Service. The login and registration endpoints must be accessible without an existing JWT.

## 5. Kubernetes Service Exposure

Only the ALB is exposed externally. All application services use Kubernetes ClusterIP services.

| Service | Kubernetes Service Type | Access |
|---|---|---|
| Frontend NGINX | ClusterIP | Through ALB |
| Kong Proxy | ClusterIP | Through ALB |
| Auth Service | ClusterIP | Internal through Kong |
| Products Service | ClusterIP | Internal through Kong |
| Orders Service | ClusterIP | Internal through Kong |
| Kitchen Service | ClusterIP | Internal through Kong |

The Kong Admin API should remain private and should not be exposed through the public ALB.

## 6. ALB Ingress Routing

The AWS Load Balancer Controller watches the Kubernetes Ingress resource and provisions the ALB routing configuration.

| Path | Target Service |
|---|---|
| `/` | Frontend NGINX |
| `/assets/*` | Frontend NGINX |
| `/api/*` | Kong Proxy |

Example Ingress configuration:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: application-ingress
  namespace: default
  annotations:
    alb.ingress.kubernetes.io/scheme: internet-facing
    alb.ingress.kubernetes.io/target-type: ip
    alb.ingress.kubernetes.io/listen-ports: '[{"HTTPS":443}]'
    alb.ingress.kubernetes.io/certificate-arn: "<ACM-CERTIFICATE-ARN>"
spec:
  ingressClassName: alb
  rules:
    - http:
        paths:
          - path: /api
            pathType: Prefix
            backend:
              service:
                name: kong-proxy
                port:
                  number: 8000

          - path: /
            pathType: Prefix
            backend:
              service:
                name: frontend
                port:
                  number: 8080
```

Replace the certificate ARN with your ACM certificate ARN. Configure a DNS record pointing your application domain to the ALB.

## 7. Security Considerations

- Use HTTPS for all external application traffic.
- Keep backend microservices internal using ClusterIP services.
- Do not expose the Kong Admin API publicly.
- Configure JWT validation for protected API routes.
- Apply rate limiting to login and other sensitive endpoints.
- Store JWT signing private keys securely in AWS Secrets Manager.
- Use IAM roles for service accounts (IRSA) or EKS Pod Identity where AWS access is required.
- Apply Kubernetes NetworkPolicies to restrict unnecessary communication between services.
- Implement application-level authorization in backend services for sensitive operations.

## 8. Overall Architecture Summary

- **Single ALB:** Acts as the external entry point for the application.
- **Frontend NGINX:** Serves the React frontend.
- **Kong API Gateway:** Handles backend API routing, JWT authentication and rate limiting.
- **Auth Service:** Generates JWT tokens after successful login.
- **Backend Microservices:** Auth, Products, Orders and Kitchen remain internal to EKS.
- **AWS Load Balancer Controller:** Manages ALB resources based on Kubernetes Ingress configuration.

This architecture provides centralized API management, secure service communication, and a scalable deployment model on Amazon EKS.
