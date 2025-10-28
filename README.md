# WhatsApp AI Real Estate Lead Agent (South Africa)

A comprehensive, POPIA-compliant WhatsApp AI chatbot designed specifically for the South African real estate market. This intelligent agent handles lead capture, qualification, property matching, and appointment scheduling 24/7.

## Features

### Core Capabilities
- **24/7 Lead Capture & Qualification**: Automated lead qualification with intelligent conversation flow
- **Property Matching Engine**: AI-powered property recommendations based on preferences
- **Appointment Scheduling**: Integrated calendar booking for property viewings
- **Multi-Language Support**: English and Afrikaans support for South African market
- **CRM Integration**: Seamless integration with HubSpot and Zoho CRM
- **POPIA Compliance**: Full compliance with South African data protection laws

### AI-Powered Features
- **Natural Language Understanding**: Powered by OpenAI GPT-4
- **Context-Aware Conversations**: Remembers conversation history and preferences
- **FAQ Handling**: Instant answers about levies, rates, schools, and market conditions
- **Objection Handling**: Trained to handle common objections professionally

### South African Market Specifics
- **Currency**: ZAR (South African Rand)
- **Property Types**: Houses, Townhouses, Apartments, Farms, Commercial
- **Transfer Duty Calculator**: Built-in calculator for SA transfer duty
- **Regional Knowledge**: Province and suburb-specific information
- **Local Compliance**: POPIA consent management and data protection

## Technology Stack

- **Backend**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Cache/Queue**: Redis for caching and session management
- **AI**: OpenAI GPT-4 for conversational AI
- **WhatsApp**: Twilio WhatsApp Business API
- **CRM**: HubSpot and Zoho integrations
- **Calendar**: Google Calendar integration
- **Task Queue**: Celery for background jobs
- **Monitoring**: Loguru + Sentry for logging and error tracking

## Architecture

```
whatsapp-ai-lead-agent/
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── webhooks.py      # WhatsApp webhooks
│   │   │   │   ├── properties.py    # Property management
│   │   │   │   ├── leads.py         # Lead management
│   │   │   │   └── admin.py         # Admin dashboard
│   │   │   └── router.py
│   │   └── deps.py                  # Dependencies
│   ├── core/
│   │   ├── config.py                # Configuration
│   │   ├── security.py              # Security utilities
│   │   └── logging.py               # Logging setup
│   ├── models/
│   │   ├── lead.py                  # Lead models
│   │   ├── property.py              # Property models
│   │   ├── conversation.py          # Conversation models
│   │   └── consent.py               # POPIA consent models
│   ├── services/
│   │   ├── whatsapp_service.py      # WhatsApp integration
│   │   ├── ai_service.py            # OpenAI integration
│   │   ├── crm_service.py           # CRM integrations
│   │   ├── property_service.py      # Property matching
│   │   ├── calendar_service.py      # Calendar integration
│   │   └── consent_service.py       # POPIA compliance
│   ├── schemas/
│   │   ├── lead.py                  # Lead schemas
│   │   ├── property.py              # Property schemas
│   │   └── webhook.py               # Webhook schemas
│   ├── db/
│   │   ├── base.py                  # Database base
│   │   └── session.py               # Database session
│   ├── utils/
│   │   ├── transfer_duty.py         # SA transfer duty calculator
│   │   ├── validators.py            # Input validators
│   │   └── formatters.py            # Data formatters
│   └── main.py                      # Application entry point
├── alembic/                         # Database migrations
├── tests/                           # Test suite
├── docker-compose.yml               # Docker configuration
├── Dockerfile                       # Docker image
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment template
└── README.md                        # This file
```

## Installation

### Prerequisites
- Python 3.11+
- PostgreSQL 14+
- Redis 7+
- Twilio account with WhatsApp Business API access
- OpenAI API account
- (Optional) Docker and Docker Compose

### Quick Start with Docker

```bash
# Clone the repository
git clone <your-repo-url>
cd WhatsApp-AI-real-estate-lead-agent

# Copy environment file
cp .env.example .env

# Edit .env with your credentials
nano .env

# Start services with Docker Compose
docker-compose up -d

# Run database migrations
docker-compose exec app alembic upgrade head

# Create admin user
docker-compose exec app python -m app.scripts.create_admin
```

### Manual Installation

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env with your credentials
nano .env

# Start PostgreSQL and Redis (using Docker or locally)
# PostgreSQL: docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=password postgres:14
# Redis: docker run -d -p 6379:6379 redis:7

# Run database migrations
alembic upgrade head

# Start the application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# In another terminal, start Celery worker
celery -A app.core.celery_app worker --loglevel=info

# In another terminal, start Celery beat (scheduled tasks)
celery -A app.core.celery_app beat --loglevel=info
```

## Configuration

### WhatsApp Business API Setup

1. **Create Twilio Account**: Sign up at https://www.twilio.com
2. **Enable WhatsApp**: Activate WhatsApp Business API in your Twilio console
3. **Get Your Number**: Request a WhatsApp-enabled number (must be South African +27 number)
4. **Configure Webhook**: Set the webhook URL to `https://your-domain.com/api/v1/webhooks/whatsapp`
5. **Add Credentials**: Update `.env` with your Twilio credentials

### OpenAI Setup

1. **Create Account**: Sign up at https://platform.openai.com
2. **Generate API Key**: Create an API key in your dashboard
3. **Add to .env**: Update `OPENAI_API_KEY` in your `.env` file

### CRM Integration

#### HubSpot
```bash
# Get API key from HubSpot account settings
HUBSPOT_API_KEY=your_api_key
HUBSPOT_PORTAL_ID=your_portal_id
```

#### Zoho CRM
```bash
# Follow Zoho OAuth flow to get credentials
ZOHO_CLIENT_ID=your_client_id
ZOHO_CLIENT_SECRET=your_client_secret
ZOHO_REFRESH_TOKEN=your_refresh_token
```

### Google Calendar Integration

1. Create a project in Google Cloud Console
2. Enable Google Calendar API
3. Create OAuth 2.0 credentials
4. Add credentials to `.env`

## POPIA Compliance

This application is designed with POPIA compliance in mind:

- **Explicit Consent**: Users must opt-in before receiving marketing messages
- **Consent Logging**: All consents are logged with timestamps and stored securely
- **Right to Access**: Users can request their data via the chatbot
- **Right to Deletion**: Users can request data deletion with "DELETE MY DATA"
- **Opt-Out**: Users can opt out anytime by typing "STOP" or "UNSUBSCRIBE"
- **Data Security**: All personal data is encrypted at rest and in transit
- **Data Retention**: Configurable retention periods (default: 365 days)
- **Audit Trail**: Complete audit trail of all data operations

## Usage

### For End Users (Prospects)

Users can interact with the bot by sending a WhatsApp message to your business number:

```
User: Hi
Bot: Welcome to [Company Name]! I'm your AI property assistant.

Before we start, I need your consent to process your information
according to POPIA. Type YES to continue.

User: Yes
Bot: Thank you! I'm here to help you find your dream property in
South Africa. What type of property are you looking for?
```

### For Administrators

Access the admin dashboard at `http://your-domain.com/admin` to:
- View and manage leads
- Monitor conversations
- View analytics and reports
- Manage property listings
- Configure AI responses
- Review POPIA consent logs

## API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_ai_service.py
```

## Deployment

### Production Checklist

- [ ] Update all credentials in `.env`
- [ ] Set `ENVIRONMENT=production`
- [ ] Set `DEBUG=False`
- [ ] Use strong `SECRET_KEY`
- [ ] Enable HTTPS/SSL
- [ ] Configure firewall rules
- [ ] Set up monitoring (Sentry)
- [ ] Configure backups for PostgreSQL
- [ ] Set up log rotation
- [ ] Test POPIA compliance flows
- [ ] Configure rate limiting
- [ ] Set up domain and DNS
- [ ] Configure Twilio webhook with HTTPS URL

### Deploy to VPS/Cloud

```bash
# Use Docker Compose for production
docker-compose -f docker-compose.prod.yml up -d

# Or use managed services like:
# - Railway.app
# - Render.com
# - DigitalOcean App Platform
# - AWS ECS/Fargate
# - Google Cloud Run
```

## Monitoring

- **Application Logs**: Check logs with `docker-compose logs -f app`
- **Celery Monitoring**: Access Flower at `http://localhost:5555`
- **Database**: Use pgAdmin or any PostgreSQL client
- **Error Tracking**: View errors in Sentry dashboard

## Support

For issues, questions, or contributions, please contact:
- Email: support@yourcompany.co.za
- Website: https://yourcompany.co.za

## License

Proprietary - All rights reserved

## Compliance

This software complies with:
- POPIA (Protection of Personal Information Act, 2013)
- WhatsApp Business Policy
- OpenAI Usage Guidelines
- Twilio Acceptable Use Policy
