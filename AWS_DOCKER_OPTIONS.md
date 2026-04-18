# Deploy Docker on AWS (3 Options)

You have Docker everything ready. Here's how to run on AWS with Docker.

---

## 🎯 Choose Your AWS Option

| Option | Cost | Setup | Scaling | Best For |
|--------|------|-------|---------|----------|
| **ECS Fargate** | $0.015/CPU/hr | 15 min | Auto | Simplest, fully managed |
| **ECS EC2** | $0.10/hr | 10 min | Manual | Cheaper, more control |
| **EKS** | $0.10/hr + nodes | 30 min | Auto | Complex multi-region |

---

## 🚀 **OPTION 1: ECS Fargate (Recommended - Simplest)**

### Why Fargate?
- ✅ No servers to manage
- ✅ Auto-scales containers
- ✅ Faster deployment than EC2
- ✅ Pay only for CPU/memory used
- ✅ Built-in security

### Step 1: Create ECR Repository (AWS Container Registry)

```bash
# In PowerShell
$AWS_ACCOUNT_ID = aws sts get-caller-identity --query Account --output text
$AWS_REGION = "us-east-1"

# Create ECR repository
aws ecr create-repository `
  --repository-name multi-agent-platform `
  --region $AWS_REGION

# Login to ECR
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
```

### Step 2: Build & Push Docker Image

```bash
# Build image
docker build -t multi-agent-platform:latest .

# Tag for ECR
docker tag multi-agent-platform:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/multi-agent-platform:latest

# Push to ECR
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/multi-agent-platform:latest
```

### Step 3: Create ECS Cluster

```bash
# Create cluster
aws ecs create-cluster --cluster-name multi-agent-cluster --region $AWS_REGION

# Create CloudWatch log group
aws logs create-log-group --log-group-name /ecs/multi-agent-platform --region $AWS_REGION
```

### Step 4: Create Task Definition

Use the `ecs-task-definition.json` file in this repo (I'll create it).

```bash
aws ecs register-task-definition `
  --cli-input-json file://ecs-task-definition.json `
  --region $AWS_REGION
```

### Step 5: Create ECS Service

```bash
aws ecs create-service `
  --cluster multi-agent-cluster `
  --service-name multi-agent-service `
  --task-definition multi-agent-platform:1 `
  --desired-count 2 `
  --launch-type FARGATE `
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}" `
  --region $AWS_REGION
```

### Step 6: Add Load Balancer

```bash
# Create ALB
aws elbv2 create-load-balancer `
  --name multi-agent-alb `
  --subnets subnet-xxx subnet-yyy `
  --security-groups sg-xxx `
  --region $AWS_REGION

# Create target group
aws elbv2 create-target-group `
  --name multi-agent-targets `
  --protocol HTTP `
  --port 8010 `
  --vpc-id vpc-xxx `
  --target-type ip `
  --health-check-path /health `
  --region $AWS_REGION
```

---

## 💰 **OPTION 2: ECS on EC2 (Cheaper)**

Runs containers on EC2 instances you control.

### Cost
- t3.medium: ~$0.04/hour (~$30/month)
- 4GB RAM, 2 vCPU
- Much cheaper than Fargate for consistent workloads

### Setup

```bash
# 1. Launch EC2 instance with ECS AMI
aws ec2 run-instances `
  --image-id ami-0c1bea58988953d69 `
  --instance-type t3.medium `
  --key-name your-key-pair `
  --security-groups default `
  --iam-instance-profile Name=ecsInstanceProfile `
  --region $AWS_REGION

# 2. Register instance with ECS cluster
# (EC2 automatically joins if you use ECS-optimized AMI)

# 3. Deploy with docker-compose (same as local)
docker-compose -f docker-compose.yml up -d
```

---

## 🐳 **OPTION 3: Run Docker on EC2 Directly (Fastest)**

Skip ECS, just use Docker on raw EC2.

### Why?
- ✅ Fastest deployment (5 minutes)
- ✅ Full control
- ✅ Same as local
- ✅ Cheapest option (~$30/month)

### Setup

```bash
# 1. Launch EC2 (Ubuntu 22.04)
# Use the `EC2_SETUP.md` but with Docker

# 2. SSH in and install Docker
sudo apt-get update
sudo apt-get install -y docker.io docker-compose
sudo usermod -aG docker ubuntu

# 3. Clone your repo
git clone https://github.com/YOUR_USERNAME/multi-agent-platform.git
cd multi-agent-platform

# 4. Create .env with AWS settings
cat > .env << 'EOF'
LLM_PROVIDER=groq
GROQ_API_KEY=your-groq-key
JWT_SECRET=your-secret
VITE_API_BASE_URL=http://your-ec2-ip:3000
EOF

# 5. Start everything
docker-compose up -d

# 6. View logs
docker-compose logs -f
```

---

## 🏆 **My Recommendation**

**For speed + cost:** Use **Option 3** (Docker on EC2)
- Deploy in 5 minutes
- $30/month
- Same as local development

**For zero maintenance:** Use **Option 1** (Fargate)
- Fully managed
- Auto-scaling
- ~$50-100/month

**For maximum savings:** Use **Option 2** (ECS EC2)
- Best price/performance
- More complex setup
- $30/month

---

## 📋 Files I'll Create for You

1. `ecs-task-definition.json` — Fargate config
2. `ecs-task-definition-ec2.json` — ECS EC2 config
3. `docker-compose.aws.yml` — AWS-optimized compose
4. `AWS_DOCKER_DEPLOYMENT.md` — Full step-by-step guide

---

## ⚡ Quick Start (Option 3 - Easiest)

```bash
# 1. From your local machine, push to GitHub (you just did this ✓)

# 2. SSH into EC2
ssh -i your-key.pem ubuntu@your-ec2-ip

# 3. Install Docker & clone
sudo apt-get update && sudo apt-get install -y docker.io docker-compose
git clone https://github.com/YOUR_USERNAME/multi-agent-platform.git
cd multi-agent-platform

# 4. Set environment
echo "GROQ_API_KEY=xxx" > .env
echo "JWT_SECRET=xxx" >> .env

# 5. Start
docker-compose up -d

# 6. Test
curl http://localhost:8010/health
```

**Total time: 10 minutes**
**Total cost: $30/month**

---

## Next Steps

1. Choose an option (I recommend Option 3)
2. I'll provide the exact config files
3. Follow the deployment guide
4. Done!

Which option do you prefer?
