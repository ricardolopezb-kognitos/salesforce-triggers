# Salesforce Event Integration Service

A comprehensive service for receiving and processing Salesforce events through multiple channels.

## Overview

This service provides two methods for receiving Salesforce events:

1. **Outbound Messages** (SOAP/XML) - Workflow-based webhooks for CRM object changes
2. **Platform Events (Pub/Sub API)** - Real-time event streaming using gRPC and Change Data Capture

## Features

- **FastAPI-based webhook receiver** for push notifications
- **Platform Events Pub/Sub API subscriber** for real-time event streaming
- **Dual integration support:**
  - Handles Salesforce Outbound Messages (SOAP/XML format)
  - Subscribes to Platform Events via gRPC Pub/Sub API
- Validates Salesforce Organization ID (optional for Outbound Messages)
- Session-based authentication for Platform Events via SOAP login
- Comprehensive logging of all events
- Returns proper SOAP acknowledgments for Outbound Messages
- Real-time Avro payload decoding for Platform Events
- Health check endpoints for monitoring

## Supported Event Types

### 1. Outbound Messages
- **Format:** SOAP/XML
- **Protocol:** HTTP POST webhook
- **Endpoint:** `/webhooks/salesforce/contact-name-update`
- **Use case:** Contact changes from Salesforce CRM via Workflow Rules
- **Auth:** Organization ID validation (optional)
- **Response:** SOAP acknowledgment

### 2. Platform Events (Pub/Sub API)
- **Format:** Avro binary (auto-decoded)
- **Protocol:** gRPC streaming
- **Topic:** `/data/ContactChangeEvent` (configurable)
- **Use case:** Real-time Change Data Capture for any Salesforce object
- **Auth:** Salesforce session ID via SOAP login
- **Mode:** Long-running subscriber (not webhook)

## Prerequisites

- Python 3.9+
- Poetry (Python package manager)
- ngrok (for exposing local server to Salesforce webhooks - Outbound Messages only)
- Salesforce account with appropriate permissions
  - For Outbound Messages: Workflow Rules or Process Builder access
  - For Platform Events: API access and Change Data Capture enabled

## Installation

1. **Navigate to the project directory:**
   ```bash
   cd ~/sandbox/salesforce-trigger
   ```

2. **Install dependencies with Poetry:**
   ```bash
   poetry install
   ```

3. **Create environment file:**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` or `.envrc` and configure based on which integrations you need:

   **For Platform Events (required to use platform_events.py):**
   ```bash
   export SALESFORCE_USERNAME=your_salesforce_username
   export SALESFORCE_PASSWORD=your_salesforce_password
   export SALESFORCE_SECURITY_TOKEN=your_security_token
   export SALESFORCE_INSTANCE_URL=https://your-instance.my.salesforce.com
   ```

## Running the Service Locally

You can run different components based on your integration needs:

### Option 1: FastAPI Webhook Receiver (for Outbound Messages)

**Start the FastAPI Server:**

```bash
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The server will start on `http://localhost:8000`

You can verify it's running by visiting:
- `http://localhost:8000` - Service info
- `http://localhost:8000/health` - Health check

### Option 2: Platform Events Subscriber (for real-time event streaming)

**Run the Platform Events subscriber:**

```bash
# If using direnv (recommended)
direnv allow  # Load environment variables from .envrc

# Or manually source environment variables
source .envrc

cd platform_events
poetry run python -m grpc_tools.protoc --proto_path=../ pubsub_api.proto --python_out=. --grpc_python_out=.
poetry run python run platform_events.py
```

This will:
1. Authenticate with Salesforce via SOAP login
2. Extract session credentials (sessionId, instanceUrl, tenantId)
3. Connect to Salesforce Pub/Sub API via gRPC
4. Subscribe to `/data/ContactChangeEvent` topic
5. Listen for real-time Contact change events
6. Decode and log Avro payloads as JSON

**Expected output:**
```
Subscribing to /data/ContactChangeEvent
[ Nov 05, 2025 2:30PM PST ] The subscription is active.
Number of events received:  1
Got an event! {"ChangeEventHeader": {...}, "FirstName": "John", "LastName": "Doe", ...}
```


### Step 2: Expose Your Local Server with ngrok (Webhooks Only)

**Note:** ngrok is only required for **Outbound Messages**. Platform Events subscribers connect directly to Salesforce's Pub/Sub API and don't need ngrok.

Since Salesforce needs to reach your local machine for webhooks, you need to expose it via ngrok:

1. **Install ngrok** (if not already installed):
   - Visit: https://ngrok.com/download
   - Or via Homebrew: `brew install ngrok`

2. **Sign up for a free ngrok account:**
   - Visit: https://dashboard.ngrok.com/signup
   - Get your auth token from: https://dashboard.ngrok.com/get-started/your-authtoken

3. **Configure ngrok with your auth token:**
   ```bash
   ngrok config add-authtoken YOUR_AUTH_TOKEN
   ```

4. **Start ngrok tunnel:**
   ```bash
   ngrok http 8000
   ```

   You'll see output like:
   ```
   Forwarding  https://1234-56-78-910-11.ngrok-free.app -> http://localhost:8000
   ```

5. **Copy the HTTPS URL** - This is your webhook endpoint URL that you'll configure in Salesforce.

   Your webhook URL will be:

   **For Outbound Messages:**
   ```
   https://YOUR-NGROK-URL.ngrok-free.app/webhooks/salesforce/contact-name-update
   ```

## Configuring Salesforce

See [SALESFORCE_SETUP.md](./SALESFORCE_SETUP.md) for detailed step-by-step instructions.

### For Outbound Messages:
1. Creating a Workflow Rule
2. Configuring an Outbound Message
3. Selecting Contact fields to send
4. Setting up the webhook endpoint URL
5. Testing the integration

### For Platform Events (Change Data Capture):
1. Enabling Change Data Capture for Contact object
2. Selecting fields to track
3. No webhook configuration needed - direct gRPC connection
4. Configuring authentication credentials
5. Testing with Contact changes

## Testing

### Testing Outbound Messages

1. Ensure both the FastAPI server and ngrok are running
2. Log into your Salesforce org
3. Create a new Contact
4. Check your terminal logs - you should see the webhook payload logged

**Expected Log Output for Outbound Messages:**

```
2024-11-04 09:00:00 - app.main - INFO - Received webhook from 13.108.xxx.xxx
2024-11-04 09:00:00 - app.main - INFO - Raw XML payload received:
2024-11-04 09:00:00 - app.main - INFO - <?xml version="1.0" encoding="UTF-8"?>...
2024-11-04 09:00:00 - app.main - INFO - ================================================================================
2024-11-04 09:00:00 - app.main - INFO - SALESFORCE EVENT
2024-11-04 09:00:00 - app.main - INFO - ================================================================================
2024-11-04 09:00:00 - app.main - INFO - Organization ID: 00D...
2024-11-04 09:00:00 - app.main - INFO - Contact Details:
2024-11-04 09:00:00 - app.main - INFO - --------------------------------------------------------------------------------
2024-11-04 09:00:00 - app.main - INFO -   Id: 003...
2024-11-04 09:00:00 - app.main - INFO -   FirstName: John
2024-11-04 09:00:00 - app.main - INFO -   LastName: Doe
2024-11-04 09:00:00 - app.main - INFO -   Email: john.doe@example.com
```

### Testing Platform Events

1. Ensure the Platform Events subscriber is running
2. Make sure Change Data Capture is enabled for Contact object in Salesforce
3. Log into your Salesforce org
4. Update a Contact's information (name, email, phone, etc.)
5. Check your terminal - you should see the change event logged

**Expected Log Output for Platform Events:**

```
Subscribing to /data/ContactChangeEvent
[ Nov 05, 2025 2:30PM PST ] The subscription is active.
[ Nov 05, 2025 2:32PM PST ] The subscription is active.
Number of events received:  1
Got an event! {
  "ChangeEventHeader": {
    "entityName": "Contact",
    "recordIds": ["0033t00003EXAMPLE"],
    "changeType": "UPDATE",
    "changeOrigin": "com/salesforce/api/soap/59.0",
    "transactionKey": "...",
    "commitNumber": 12345678901234,
    "commitTimestamp": 1699200000000
  },
  "FirstName": "John",
  "LastName": "Doe",
  "Email": "john.doe@example.com",
  "Phone": "+1-555-0100"
}
```

## Project Structure

```
salesforce-trigger/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app and webhook endpoints
│   ├── models.py        # Pydantic models for data validation
│   └── security.py      # Security and validation utilities
├── platform_events/
│   ├── platform_events.py      # Pub/Sub API subscriber (gRPC)
│   ├── pubsub_api_pb2.py       # Protocol Buffer definitions
│   └── pubsub_api_pb2_grpc.py  # gRPC stubs
├── pubsub_api.proto     # Salesforce Pub/Sub API protobuf schema
├── pyproject.toml       # Poetry dependencies
├── poetry.lock          # Locked dependency versions
├── .env.example         # Environment variables template
├── .envrc               # Environment variables (gitignored)
├── .gitignore
├── README.md            # This file
└── SALESFORCE_SETUP.md  # Salesforce configuration guide
```

## Webhook Endpoints

### Outbound Messages Endpoint

**POST** `/webhooks/salesforce/contact-name-update`

- **Content-Type:** `text/xml` (SOAP/XML)
- **Auth:** Optional Organization ID validation
- **Response:** SOAP acknowledgment (XML)

Accepts Salesforce Outbound Message format and returns proper SOAP acknowledgment.

## Adding Custom Business Logic

To add your own processing logic, edit the code in the marked sections:

**For Outbound Messages** (`app/main.py`, line ~181):
```python
# TODO: Add your custom business logic here
# Examples:
# - Store contact in local database
# - Send notification to Slack/Email
# - Trigger downstream workflow
# - Update CRM system
# - etc.
```

**For Platform Events** (`platform_events/platform_events.py`, line ~96):
```python
decoded = decode(schema, payloadbytes)
print("Got an event!", json.dumps(decoded))
# TODO: Add your custom business logic here
# Examples:
# - Store event in database
# - Trigger data processing pipeline
# - Send to message queue
# - Update analytics dashboard
# - Sync with external systems
```

## Security Considerations

For production use, consider implementing:

**For Outbound Messages:**
1. **Organization ID Validation** - Set `SALESFORCE_ORG_ID` in `.env`
2. **IP Whitelisting** - Implement `validate_salesforce_ip()` in `app/security.py`
3. **HTTPS Only** - Use proper SSL certificates (not just ngrok)
4. **Rate Limiting** - Add middleware to prevent abuse

**For Platform Events:**
1. **Secure Credential Storage** - Use secrets management (AWS Secrets Manager, HashiCorp Vault, etc.)
2. **Dedicated Integration User** - Create API-only user with minimal permissions
3. **Session Management** - Implement automatic session refresh
4. **Connection Security** - Keep SSL/TLS verification enabled

**General:**
1. **Monitoring & Alerts** - Track event delivery and failures
2. **Error Handling** - Implement retry logic and dead letter queues
3. **Logging** - Log all events securely (mask sensitive data)

## Troubleshooting

### Outbound Messages: Webhook not receiving data

1. Check that both FastAPI and ngrok are running
2. Verify the webhook URL in Salesforce matches your ngrok URL
3. Check Salesforce Outbound Message queue: **Setup → Outbound Messages → View Outbound Message Queue**
4. Verify the Workflow Rule is active and criteria are met
5. Check logs for errors

### Outbound Messages: Salesforce keeps retrying

If Salesforce keeps resending the webhook:
- Your endpoint must return a 200 OK status with SOAP acknowledgment
- Check for errors in your endpoint logic
- Verify the SOAP response format is correct

### Webhooks: ngrok session expired

Free ngrok URLs expire. If your tunnel closes:
1. Restart ngrok
2. Update the webhook URL in Salesforce with the new ngrok URL

### Platform Events: Connection issues

If the subscriber can't connect:

1. **Check credentials in `.envrc`:**
   - Verify username, password, security token are correct
   - Verify instance URL is correct (e.g., `https://your-instance.my.salesforce.com`)

2. **Authentication errors:**
   - Run `source .envrc` to load environment variables
   - Check if security token is still valid (reset if needed)
   - Verify API access is enabled for your user

3. **gRPC connection errors:**
   - Check firewall/proxy settings
   - Verify outbound connections to `api.pubsub.salesforce.com:7443` are allowed
   - Check network connectivity

4. **No events received:**
   - Verify Change Data Capture is enabled for Contact object
   - Make a change to a Contact in Salesforce
   - Check which fields are tracked in CDC settings
   - Look for "The subscription is active" messages (means it's working, just no changes yet)