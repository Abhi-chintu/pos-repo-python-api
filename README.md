# pos-repo-python-api
This repository is about the python application designed basic pos setup to explore on API gateway integration with EKS and application

# EKS Deployment Guide with Helm - Counter POS Application

## Prerequisites
  1. helm version
  2. kubectl version --client
  3. eksctl
  4. EKS cluster
  5. Create ECR repositorties or Docker registry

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

## IRSA setup for EBS volume

    eksctl utils associate-iam-oidc-provider \
    --region ap-south-1 \
    --cluster eksCluster \
    --approve

    eksctl create iamserviceaccount \
    --cluster eksCluster \
    --namespace kube-system \
    --name ebs-csi-controller-sa \
    --override-existing-serviceaccounts \
    --attach-policy-arn arn:aws:iam::aws:policy/service-role/AmazonEBSCSIDriverPolicy \
    --approve \
    --region ap-south-1

## Install the EBS CSI driver addon

    aws eks create-addon \
    --cluster-name eksCluster \
    --addon-name aws-ebs-csi-driver \
    --service-account-role-arn arn:aws:iam::<ACCOUNT_ID>:role/eksctl-eksdemo-addon-iamserviceaccount-kube-s-Role1-nDrEZYpK9OqN

## Create storageclass if not already applied

    cd k8s/

    kubectl apply -f storage-class.yaml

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
    
    eksctl delete cluster --name=eksCluster                   --region=ap-south-1

