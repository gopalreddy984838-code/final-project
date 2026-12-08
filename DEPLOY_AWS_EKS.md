# Deploy Waypoint Travel AI to AWS EKS with Terraform, ECR and GitHub Actions

## What Terraform creates

- VPC with two public subnets in two Availability Zones (no NAT Gateway to avoid its hourly cost)
- Internet Gateway and public routes
- EKS control plane and managed EC2 node group
- Two private ECR repositories (backend and frontend)
- GitHub Actions OIDC identity provider and a deploy IAM role
- EKS access entry and cluster-admin access policy for that GitHub role

The worker nodes are in public subnets with public IP assignment. This is a cost-conscious learning setup, not a hardened production network. For production, move nodes to private subnets, add NAT or VPC endpoints, restrict the EKS public endpoint, and use least-privilege Kubernetes RBAC.

## 0. Important notes about this exact source archive

- The uploaded archive did not include the React `src/` files referenced by `frontend/index.html`. A small working React interface has been added under `frontend/src/` so the frontend image can build. Replace it with your original UI source if you have it.
- The current backend implementation in `backend/app/llm/gateway.py` calls the Velona gateway and reads `VELONA_API_KEY` / `VELONA_MODEL`. It does **not** read `GROQ_API_KEY` or `OPENAI_API_KEY`, despite those provider names appearing in earlier deployment discussion. Add the Velona key as a GitHub Actions secret named `VELONA_API_KEY`, or update the application gateway before deploying with Groq/OpenAI.
- The backend uses LangGraph `MemorySaver` (in-memory checkpointing). The backend Deployment is intentionally set to one replica so approval threads do not randomly disappear between pods. Add durable PostgreSQL checkpointing before scaling the backend horizontally.
- The AviationStack MCP command configured in the source (`python -m aviationstack_mcp`) does not have a corresponding package in `backend/requirements.txt`; its server will be unavailable until that MCP server package/command is installed and validated. The MCP client catches server discovery failures and continues with other servers.
- No database service is provisioned because the supplied application currently uses the in-memory checkpointer. `DATABASE_URL` is present in settings but is not wired into the current graph.
- `.env` files, `node_modules`, caches and compiled Python files are excluded from the deployment ZIP. Do not commit real credentials.

## 1. Prerequisites on your Windows machine

Install and verify:

- AWS CLI v2: `aws --version`
- Terraform >= 1.6: `terraform -version`
- kubectl: `kubectl version --client`
- Docker Desktop: `docker --version`
- GitHub CLI: `gh --version`

Authenticate AWS locally with an IAM identity allowed to create VPC, EKS, ECR and IAM resources:

```powershell
aws configure
aws sts get-caller-identity
```

Authenticate GitHub CLI and select the target repository:

```powershell
gh auth login
$repo = gh repo view --json nameWithOwner --jq .nameWithOwner
$repo
```

## 2. Create AWS infrastructure with Terraform

From the repository root:

```powershell
cd terraform
Copy-Item terraform.tfvars.example terraform.tfvars
notepad terraform.tfvars
```

Set `github_owner` and `github_repo` to the exact GitHub owner and repository. Keep `github_branch = "main"` if deployments come from main.

If this AWS account already has a GitHub OIDC provider (for example, from another EKS project), do not create a duplicate. Find its ARN:

```powershell
aws iam list-open-id-connect-providers --query "OpenIDConnectProviderList[?contains(Arn, 'token.actions.githubusercontent.com')].Arn" --output text
```

Set `create_github_oidc_provider = false` and `github_oidc_provider_arn = "<the ARN returned above>"` in `terraform.tfvars`. Otherwise leave `create_github_oidc_provider = true`.

Then:

```powershell
terraform init
terraform fmt -recursive
terraform validate
terraform plan
terraform apply
```

Review the plan and type `yes` to create resources. EKS creation can take several minutes.

Show outputs:

```powershell
terraform output
terraform output -raw github_actions_role_arn
```

Configure your local kubectl context:

```powershell
aws eks update-kubeconfig --region ap-south-1 --name waypoint-travel-eks
kubectl get nodes
```

If you changed `project_name` or region, use the actual Terraform outputs instead of the example cluster name.

## 3. Configure GitHub repository variables

Return to the repository root and set the variables on the specific repository:

```powershell
cd ..
$repo = gh repo view --json nameWithOwner --jq .nameWithOwner
$roleArn = terraform -chdir=terraform output -raw github_actions_role_arn
```

If your Terraform CLI does not support `-chdir`, run `terraform output -raw github_actions_role_arn` while inside the `terraform` folder and copy the value.

```powershell
gh variable set AWS_REGION --repo $repo --body "ap-south-1"
gh variable set EKS_CLUSTER_NAME --repo $repo --body "waypoint-travel-eks"
gh variable set ECR_BACKEND_REPOSITORY --repo $repo --body "waypoint-travel-backend"
gh variable set ECR_FRONTEND_REPOSITORY --repo $repo --body "waypoint-travel-frontend"
gh variable set AWS_ROLE_ARN --repo $repo --body $roleArn
gh variable set LANGFUSE_HOST --repo $repo --body "https://us.cloud.langfuse.com"
gh variable set VELONA_MODEL --repo $repo --body "openai/gpt-oss-20b"
```

Change `AWS_REGION`, cluster name and Langfuse host if your Terraform settings differ.

## 4. Configure GitHub repository secrets

The current backend code uses these environment variable names:

```powershell
gh secret set VELONA_API_KEY --repo $repo
gh secret set TAVILY_API_KEY --repo $repo
 gh secret set AVIATION_STACK_API_KEY --repo $repo
 gh secret set OPENWEATHER_API_KEY --repo $repo
 gh secret set LOGFIRE_TOKEN --repo $repo
 gh secret set LANGFUSE_PUBLIC_KEY --repo $repo
 gh secret set LANGFUSE_SECRET_KEY --repo $repo
```

Each command prompts securely for the value. Press Enter to finish each secret. `VELONA_API_KEY` is required by the currently uploaded LLM gateway. The other API keys are optional; add the ones you have. The deployment workflow injects them into a Kubernetes Secret, not into the frontend image.

Verify names only:

```powershell
gh secret list --repo $repo
gh variable list --repo $repo
```

No AWS access key or AWS secret key is needed in GitHub. The workflow assumes the Terraform-created IAM role using GitHub OIDC.

## 5. Push the project and deploy

Commit and push the project to the configured `main` branch:

```powershell
git add .
git commit -m "Prepare AWS EKS deployment with Terraform and GitHub Actions"
git push origin main
```

The `Build and Deploy to Amazon EKS` workflow will:

1. Run backend tests and build the React frontend.
2. Request short-lived AWS credentials using GitHub OIDC.
3. Build and push both images to ECR using the commit SHA tag.
4. Create/update the Kubernetes ConfigMap and Secret.
5. Apply backend and frontend Deployments and Services.
6. Wait for both rollouts to finish.

## 6. Get the public application URL

After the workflow succeeds:

```powershell
kubectl get svc -n travel
kubectl get pods -n travel
```

Open the `EXTERNAL-IP` hostname of `travel-frontend` in your browser using `http://`.

Check logs and status:

```powershell
kubectl logs -n travel deployment/travel-backend
kubectl logs -n travel deployment/travel-frontend
kubectl describe pods -n travel
kubectl get events -n travel --sort-by=.lastTimestamp
```

Backend API docs are available through the frontend proxy at `http://<LOAD_BALANCER_HOST>/docs`.

## 7. Update and redeploy

Push a new commit to `main`. GitHub Actions builds new SHA-tagged images and updates the Deployments. To redeploy the same image manually:

```powershell
kubectl rollout restart deployment/travel-backend -n travel
kubectl rollout restart deployment/travel-frontend -n travel
```

## 8. Remove AWS resources when finished

From the `terraform` directory:

```powershell
terraform destroy
```

Type `yes` after reviewing the destroy plan. This removes the EKS cluster, node group, VPC, ECR repositories and OIDC role. ECR repositories are configured with `force_delete = true`, so their images are deleted too.
