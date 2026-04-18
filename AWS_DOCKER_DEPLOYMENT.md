# Deploy Docker on AWS EC2 (10 minutes)

Complete step-by-step guide to run your Docker containers on AWS.

---

## 📋 Prerequisites

- AWS Account (with EC2 & VPC access)
- AWS CLI installed locally
- Docker installed locally (optional, but helpful)
- GitHub repo with your code (you just did this ✓)
- Groq API key (from https://console.groq.com/keys)

---

## 🚀 **FASTEST OPTION: Docker on EC2**

**Why this option?**
- Deploy in 10 minutes
- $30/month (t3.medium)
- Same setup as your local machine
- Full control over everything

---

## Step 1: Launch EC2 Instance (2 minutes)

### Via AWS Console

1. Go to **EC2 Dashboard** → **Launch Instance**
2. **AMI**: Ubuntu Server 22.04 LTS (64-bit x86)
3. **Instance Type**: `t3.medium` (2 vCPU, 4 GB RAM)
   - Free tier: `t2.micro` (works but slower)
   - Recommended: `t3.small` ($0.026/hr, better performance)
4. **Storage**: 30 GB (gp3)
5. **Security Group**: Create new
   - SSH (22): Your IP only
   - HTTP (80): 0.0.0.0/0
   - HTTPS (443): 0.0.0.0/0
   - Custom TCP (8010): 0.0.0.0/0 (Orchestrator)
6. **Key Pair**: Create new, download `.pem` file
7. **Launch**

### Via AWS CLI

```powershell
# Set variables
$INSTANCE_TYPE = "t3.medium"
$AMI_ID = "ami-0c1bea58988953d69"  # Ubuntu 22.04 LTS (change region if needed)
$KEY_NAME = "your-key-pair-name"
$REGION = "us-east-1"

# Launch
aws ec2 run-instances `
  --image-id $AMI_ID `
  --instance-type $INSTANCE_TYPE `
  --key-name $KEY_NAME `
  --security-groups "multi-agent-sg" `
  --block-device-mappings "DeviceName=/dev/sda1,Ebs={VolumeSize=30,VolumeType=gp3}" `
  --region $REGION `
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=multi-agent-platform}]"

# Get instance IP
aws ec2 describe-instances `
  --filters "Name=tag:Name,Values=multi-agent-platform" `
  --query 'Reservations[0].Instances[0].PublicIpAddress' `
  --region $REGION
```

**Note:** Save the public IP address.

---

## Step 2: Connect to EC2 (1 minute)

```powershell
# Set your EC2 IP
$EC2_IP = "your-ec2-public-ip"
$KEY_FILE = "C:\path\to\your-key.pem"

# SSH in (from PowerShell)
ssh -i $KEY_FILE ubuntu@$EC2_IP
```

Or in Git Bash:
```bash
ssh -i ~/path/to/your-key.pem ubuntu@your-ec2-public-ip
```

---

## Step 3: Install Docker (3 minutes)

Once you're SSH'd into EC2:

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
sudo apt-get install -y \
  docker.io \
  docker-compose \
  curl \
  git \
  awscli \
  htop

# Add user to docker group (so you don't need sudo)
sudo usermod -aG docker ubuntu

# Enable Docker on startup
sudo systemctl enable docker

# Verify installation
docker --version
docker-compose --version
```

---

## Step 4: Clone Your Repository (1 minute)

```bash
# Clone from GitHub
git clone https://github.com/YOUR_USERNAME/multi-agent-platform.git
cd multi-agent-platform

# Verify files exist
ls -la docker-compose.aws.yml Dockerfile .env.railway.example
```

---

## Step 5: Create Environment File (1 minute)

```bash
# Create .env for AWS
cat > .env << 'EOF'
# LLM Configuration
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=mixtral-8x7b-32768

# Authentication
JWT_SECRET=your-super-secret-key-change-this
JWT_ALGORITHM=HS256

# Database
API_KEY_DB_PATH=/tmp/api_keys.db
DATABASE_URL=sqlite:////tmp/agents.db

# Server
PYTHONUNBUFFERED=1
PYTHONDONTWRITEBYTECODE=1
LOG_LEVEL=INFO

# CORS
CORS_ORIGINS=["*"]

# Environment
ENVIRONMENT=production
DEBUG=false
EOF

# Verify
cat .env
```

---

## Step 6: Start Docker Containers (2 minutes)

```bash
# Pull latest images
docker-compose -f docker-compose.aws.yml pull

# Start all services
docker-compose -f docker-compose.aws.yml up -d

# Wait 10 seconds for services to start
sleep 10

# Check status
docker-compose -f docker-compose.aws.yml ps

# View logs
docker-compose -f docker-compose.aws.yml logs -f
```

---

## Step 7: Test Your Deployment (1 minute)

```bash
# Test orchestrator health
curl http://localhost:8010/health

# Test code agent (with API key)
curl -X POST http://localhost:8003/run \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"task": "hello world"}'

# From your local machine
curl http://$EC2_IP:8010/health
```

---

## Step 8: Access from Outside (1 minute)

### Get Public URL

```bash
# From EC2
curl http://169.254.169.254/latest/meta-data/public-ipv4

# Or from your local machine
aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=multi-agent-platform" \
  --query 'Reservations[0].Instances[0].PublicIpAddress' \
  --region us-east-1
```

### Access Your App

```
http://your-ec2-public-ip:8010/health
http://your-ec2-public-ip:3000  # React frontend (if running)
```

---

## ✅ Verification Checklist

- [ ] EC2 instance running
- [ ] SSH connection successful
- [ ] Docker installed
- [ ] Repository cloned
- [ ] `.env` file created with Groq API key
- [ ] All containers running: `docker-compose ps`
- [ ] Health check passes: `curl http://localhost:8010/health`
- [ ] External access works: `curl http://your-ec2-ip:8010/health`

---

## 🔧 Useful Commands

```bash
# View logs
docker-compose -f docker-compose.aws.yml logs -f

# Restart services
docker-compose -f docker-compose.aws.yml restart

# Stop all
docker-compose -f docker-compose.aws.yml down

# Update and redeploy
git pull origin main
docker-compose -f docker-compose.aws.yml pull
docker-compose -f docker-compose.aws.yml up -d

# Check disk space
df -h

# Check memory usage
free -h

# SSH key permissions (if permission denied)
chmod 400 ~/your-key.pem
```

---

## 💰 Cost Breakdown

| Component | Cost/Month | Notes |
|-----------|-----------|-------|
| EC2 t3.small | ~$20 | 2 vCPU, 2 GB RAM |
| Data transfer | ~$5-10 | If you download models |
| EBS storage (30 GB) | ~$3 | Minimal |
| **Total** | **~$30** | Cheapest option |

---

## 🚀 Upgrade to Production

Once working, add:

### 1. Persistent Database
```bash
# Create RDS PostgreSQL
aws rds create-db-instance \
  --db-instance-identifier multi-agent-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --allocated-storage 20

# Update .env
DATABASE_URL=postgresql://user:password@multi-agent-db.xxxxx.us-east-1.rds.amazonaws.com:5432/agents
```

### 2. Auto-scaling
```bash
# Create Auto Scaling Group
aws autoscaling create-auto-scaling-group \
  --auto-scaling-group-name multi-agent-asg \
  --launch-configuration multi-agent-lc \
  --min-size 1 \
  --max-size 5 \
  --desired-capacity 2
```

### 3. Load Balancer
```bash
# Create Application Load Balancer
aws elbv2 create-load-balancer \
  --name multi-agent-alb \
  --subnets subnet-xxx subnet-yyy \
  --security-groups sg-xxx
```

### 4. SSL Certificate
```bash
# Via AWS Certificate Manager
aws acm request-certificate \
  --domain-name yourdomain.com \
  --validation-method DNS
```

---

## 🛠️ Troubleshooting

### "Permission denied" when SSH
```bash
chmod 400 your-key.pem
```

### "docker: command not found"
```bash
# Relogin or source bashrc
logout
# Then SSH back in
```

### Port already in use
```bash
# Check what's using port 8010
sudo lsof -i :8010

# Kill process
sudo kill -9 <PID>
```

### Out of disk space
```bash
# Check usage
df -h

# Clean Docker
docker system prune -a

# Or resize volume in AWS
```

### Containers keep restarting
```bash
# Check logs
docker-compose logs -f

# Check .env file
cat .env

# Verify GROQ_API_KEY is set
echo $GROQ_API_KEY
```

---

## 🎉 Summary

**You now have:**
- ✅ Docker running on AWS
- ✅ All agents containerized
- ✅ Auto-restart on failure
- ✅ CloudWatch logging
- ✅ Public URL access
- ✅ $30/month cost

**Next steps:**
1. Set up continuous deployment (GitHub Actions)
2. Add custom domain
3. Scale horizontally with load balancer
4. Set up monitoring with CloudWatch

---

**Need help?** Check CloudWatch logs:
```bash
aws logs tail /ecs/multi-agent-platform --follow
```
