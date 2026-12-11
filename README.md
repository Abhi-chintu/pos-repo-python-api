# pos-repo-python-api
This repository is about the python application designed basic pos setup to explore on API gateway integration with EKS and application

# EKS Deployment Guide with Helm - Counter POS Application

## Prerequisites
  1. helm version
  2. kubectl version --client
  3. eksctl
  4. EKS cluster
  5. Create ECR repositorties or Docker registry

## To Create EKS cluster, follow below commands on EC2 instance having IAM permission to the instance
    
    eksctl create cluster --name=eksCluster\
                      --region=ap-south-1 \
                      --zones=ap-south-1a,ap-south-1b \
    	      --version 1.30 \
    	      --without-nodegroup		
    
    
    eksctl create nodegroup --cluster=eksCluster \
                       --region=ap-south-1 \
                       --name=eks-nodegroup \
                       --node-type=t2.small \
                       --nodes=2  \
                       --nodes-min=2 \
                       --nodes-max=3 \
                       --node-volume-size=50 \
                       --ssh-access \
                       --ssh-public-key=telcloud \
                       --managed \
                       --asg-access \
                       --external-dns-access \
                       --full-ecr-access \
                       --appmesh-access \
                       --alb-ingress-access

## Create Namespace

    kubectl create namespace pos

## Create a file with MySQL credentials (keep this secure and outside source control)
## Edit the values and save as mysql-credentials.env

    cat > mysql-credentials.env << EOF
    MYSQL_DATABASE=pos
    MYSQL_USER=pos
    MYSQL_PASSWORD=your-secure-password-here
    MYSQL_ROOT_PASSWORD=your-secure-root-password-here
    EOF

## Create Kubernetes Secret from the credentials file
    kubectl -n pos create secret generic mysql-auth --from-env-file=mysql-credentials.env

## Verify secret was created
    kubectl -n pos get secrets

## Clean up the credentials file (important for security)
    rm mysql-credentials.env    

## PodIdentity setup for EBS volume (Copy the trust relationship for role)

      {
      "Version": "2012-10-17",
      "Statement": [
          {
              "Effect": "Allow",
              "Principal": {
                  "Service": "pods.eks.amazonaws.com"
              },
              "Action": [
                  "sts:AssumeRole",
                  "sts:TagSession"
              ]
          }
      ]
    }

**Attach EBSCSI Driver policy to the role**

## Now Enable eks-pod-identity-agent addon 

    kubectl get pods -n kube-system

Ensure Pod Identity pods are running

## Next we need to enable EBSCSI driver addon

1. Enable addon
2. Select EKS pod identity
3. Select the role which you have created on top

## Create storageclass if not already applied

    cd k8s/

    kubectl apply -f storage-class.yaml

## Deploying application Load balancer controller

    curl -o iam_policy.json https://raw.githubusercontent.com/kubernetes-sigs/aws-load-balancer-controller/v3.6.3/docs/install/iam_policy.json

    aws iam create-policy \
    --policy-name AWSLoadBalancerControllerIAMPolicy \
    --policy-document file://iam_policy.json

    eksctl create podidentityassociation \
    --cluster <cluster-name> \
    --namespace kube-system \
    --service-account-name alb-sa \
    --permission-policy-arns arn:aws:iam::[.replaceable]111122223333:policy/AWSLoadBalancerControllerIAMPolicy \
    --role-name AmazonEKSLoadBalancerControllerRole \
    --create-service-account \
    --region ap-south-1

    helm repo add eks https://aws.github.io/eks-charts

    helm repo update eks

    helm install aws-load-balancer-controller eks/aws-load-balancer-controller \
    -n kube-system \
    --set clusterName=<cluster-name> \
    --set serviceAccount.create=false \
    --set serviceAccount.name=alb-sa \
    --version 3.6.3
                              

## Deploy applications with helm charts

    cd k8s
    
    helm upgrade --install pos-database ./database --namespace pos

## Verify StatefulSet and PVC are bound
    kubectl -n pos get statefulsets
    kubectl -n pos get pvc
    kubectl -n pos describe pvc mysql-data-mysql-0

## Install backend services (Auth, Products, Orders, Kitchen)

    helm upgrade --install pos-backend ./backend --namespace pos

## Install frontend LoadBalancer is configured in k8s/frontend/values.yaml

    helm upgrade --install pos-frontend ./frontend --namespace pos

## Check all resources

    kubectl -n pos get deployments,statefulsets,pods,services,pvc

## Check pod status

    kubectl -n pos get pods

## View logs for a specific service (e.g., auth)

    kubectl -n pos logs -f deployment/auth

## Get the frontend LoadBalancer external IP

    kubectl -n pos get service frontend

## Clean UP

    helm uninstall pos-backend -n pos
    helm uninstall pos-frontend -n pos
    helm uninstall pos-database -n pos

    eksctl delete nodegroup   --cluster=eksCluster   --region=ap-south-1   --name=eks-nodegroup   --disable-eviction
    
    eksctl delete cluster --name=eksCluster  --region=ap-south-1

