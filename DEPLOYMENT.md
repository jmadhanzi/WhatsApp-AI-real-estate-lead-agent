# Deployment Guide

## Prerequisites

Before deploying, ensure you have:

1. A server (VPS, cloud instance, etc.) with:
   - Ubuntu 20.04+ or similar Linux distribution
   - Minimum 2GB RAM
   - Docker and Docker Compose installed
   - Public IP address or domain name

2. Required accounts:
   - Twilio account with WhatsApp Business API enabled
   - OpenAI API account
   - (Optional) HubSpot or Zoho CRM account
   - (Optional) Google Cloud account for Calendar API

## Step 1: Server Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Add user to docker group
sudo usermod -aG docker $USER
```

## Step 2: Clone Repository

```bash
git clone <your-repository-url>
cd WhatsApp-AI-real-estate-lead-agent
```

## Step 3: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

**Critical settings to configure:**

```bash
# Change from development to production
ENVIRONMENT="production"
DEBUG=False

# Set a strong secret key
SECRET_KEY="your-very-long-random-secret-key-here"

# Configure Twilio WhatsApp
TWILIO_ACCOUNT_SID="your_account_sid"
TWILIO_AUTH_TOKEN="your_auth_token"
TWILIO_WHATSAPP_NUMBER="whatsapp:+27XXXXXXXXX"
WHATSAPP_WEBHOOK_URL="https://yourdomain.com/api/v1/webhooks/whatsapp"

# Configure OpenAI
OPENAI_API_KEY="sk-your-api-key"

# Configure database (use strong password)
DATABASE_URL="postgresql+asyncpg://whatsapp_user:STRONG_PASSWORD@postgres:5432/whatsapp_leads"

# Update company info
COMPANY_NAME="Your Real Estate Company"
COMPANY_EMAIL="info@yourcompany.co.za"
COMPANY_PHONE="+27XXXXXXXXX"
COMPANY_WEBSITE="https://yourcompany.co.za"
```

## Step 4: Set Up SSL/HTTPS

WhatsApp Business API requires HTTPS. Use Let's Encrypt with Nginx:

```bash
# Install Nginx
sudo apt install nginx certbot python3-certbot-nginx -y

# Configure Nginx
sudo nano /etc/nginx/sites-available/whatsapp-ai
```

Add this configuration:

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/whatsapp-ai /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Get SSL certificate
sudo certbot --nginx -d yourdomain.com
```

## Step 5: Start Services

```bash
# Start with Docker Compose
docker-compose up -d

# Check logs
docker-compose logs -f

# Run database migrations
docker-compose exec app alembic upgrade head

# Create sample properties (optional)
docker-compose exec app python scripts/create_sample_properties.py
```

## Step 6: Configure Twilio Webhook

1. Log in to Twilio Console
2. Go to WhatsApp > Senders
3. Select your WhatsApp number
4. Under "Webhook Configuration":
   - When a message comes in: `https://yourdomain.com/api/v1/webhooks/whatsapp`
   - Method: POST
5. Save

## Step 7: Test the System

Send a WhatsApp message to your Twilio number:

```
Hi
```

You should receive an automated response with the POPIA consent request.

## Step 8: Monitoring

### Check Application Status

```bash
# View all services
docker-compose ps

# View application logs
docker-compose logs -f app

# View Celery worker logs
docker-compose logs -f celery_worker

# Check database
docker-compose exec postgres psql -U whatsapp_user -d whatsapp_leads
```

### Access Monitoring Tools

- **Application**: https://yourdomain.com
- **API Docs**: https://yourdomain.com/docs
- **Flower (Celery)**: http://yourdomain.com:5555
- **Health Check**: https://yourdomain.com/health

### Set Up Log Monitoring

Consider using:
- Sentry for error tracking (configure SENTRY_DSN in .env)
- Logrotate for log management
- Uptime monitoring (e.g., UptimeRobot, Pingdom)

## Step 9: Database Backups

Create automated backups:

```bash
# Create backup script
nano /home/user/backup-db.sh
```

Add:

```bash
#!/bin/bash
BACKUP_DIR="/home/user/backups"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

docker-compose exec -T postgres pg_dump -U whatsapp_user whatsapp_leads > $BACKUP_DIR/backup_$DATE.sql

# Keep only last 7 days
find $BACKUP_DIR -name "backup_*.sql" -mtime +7 -delete
```

```bash
# Make executable
chmod +x /home/user/backup-db.sh

# Add to crontab (daily at 2 AM)
crontab -e
# Add: 0 2 * * * /home/user/backup-db.sh
```

## Step 10: Security Checklist

- [ ] Strong database passwords set
- [ ] SECRET_KEY is random and secure
- [ ] HTTPS/SSL enabled
- [ ] Firewall configured (only ports 80, 443, 22 open)
- [ ] SSH key authentication enabled (password auth disabled)
- [ ] Regular backups scheduled
- [ ] Sentry error tracking configured
- [ ] Rate limiting enabled
- [ ] Docker containers run as non-root user

## Troubleshooting

### Issue: Webhook not receiving messages

1. Check Twilio webhook URL is correct
2. Verify HTTPS is working: `curl https://yourdomain.com/health`
3. Check application logs: `docker-compose logs -f app`
4. Verify firewall allows incoming HTTPS traffic

### Issue: Database connection errors

1. Check database is running: `docker-compose ps postgres`
2. Verify DATABASE_URL in .env
3. Check database logs: `docker-compose logs postgres`

### Issue: OpenAI API errors

1. Verify API key is correct
2. Check OpenAI account has credits
3. Review rate limits

## Scaling

For high traffic, consider:

1. **Horizontal scaling**: Run multiple app containers
2. **Database**: Use managed PostgreSQL (e.g., AWS RDS, Google Cloud SQL)
3. **Redis**: Use managed Redis (e.g., Redis Cloud)
4. **Load balancing**: Use Nginx or cloud load balancers
5. **CDN**: For serving media files

## Updates

To update the application:

```bash
# Pull latest code
git pull origin main

# Rebuild containers
docker-compose down
docker-compose build
docker-compose up -d

# Run migrations
docker-compose exec app alembic upgrade head
```

## Support

For issues or questions:
- Check logs first: `docker-compose logs`
- Review this documentation
- Contact support: support@yourcompany.co.za
