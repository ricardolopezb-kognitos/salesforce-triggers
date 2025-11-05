# Salesforce Configuration Guide

This guide walks you through configuring Salesforce to send events to your local service.

## Overview

This guide covers two types of Salesforce event integrations:

1. **Outbound Messages** - SOAP/XML webhooks triggered by Workflow Rules for CRM object changes
2. **Platform Events (Pub/Sub API)** - Real-time event streaming using gRPC and Change Data Capture

## Table of Contents

- [Part 1: Outbound Messages Setup](#part-1-outbound-messages-setup)
- [Part 2: Platform Events (Pub/Sub API) Setup](#part-2-platform-events-pubsub-api-setup)

---

# Part 1: Outbound Messages Setup

## Prerequisites

- Salesforce Administrator access (or appropriate permissions)
- Your webhook endpoint URL from ngrok (e.g., `https://YOUR-URL.ngrok-free.app/webhooks/salesforce/contact-name-update`)
- Your local FastAPI service running

## Step-by-Step Configuration

### Step 1: Navigate to Workflow Rules

1. Log in to Salesforce
2. Click on the **Setup** gear icon (top right)
3. In the Quick Find box, type: `Workflow Rules`
4. Click on **Workflow Rules** under Process Automation

### Step 2: Create a New Workflow Rule

1. Click **New Rule**
2. Select **Object:** `Contact`
3. Click **Next**

### Step 3: Configure Rule Criteria

1. **Rule Name:** `Contact Created Webhook`
2. **Description:** `Send webhook notification when a Contact is created`
3. **Evaluation Criteria:** Select `created`
   - This means the rule fires only when a record is created
4. **Rule Criteria:** Select `criteria are met`
5. Set criteria:
   - **Field:** `Contact: Created Date`
   - **Operator:** `not equal to`
   - **Value:** leave blank (or select "All records" if you want to trigger for every contact)

   **Alternative (simpler):** Select **"Formula evaluates to true"** and enter: `TRUE`
   - This will trigger for every new Contact

6. Click **Save & Next**

### Step 4: Add Workflow Action - Outbound Message

1. In the "Specify Workflow Actions" section, click **Add Workflow Action**
2. Select **New Outbound Message**

### Step 5: Configure the Outbound Message

1. **Name:** `Contact Name Update Notification`
2. **Unique Name:** `Contact_Name_Update_Notification` (auto-filled)
3. **Description:** `Sends contact data to webhook endpoint`
4. **Endpoint URL:** Enter your ngrok webhook URL
   ```
   https://YOUR-NGROK-URL.ngrok-free.app/webhooks/salesforce/contact-name-update
   ```

   **Important:** Must be HTTPS (ngrok provides this automatically)

5. **User to send as:** Leave as current user (or select a user)

6. **Protected Component:** Leave unchecked (unless needed)

7. **Send Session ID:** Check this if you want to receive the session ID (optional)

### Step 6: Select Contact Fields to Send

In the "Contact fields to send" section, select the fields you want to include in the webhook:

**Recommended fields:**
- ☑️ Contact ID
- ☑️ First Name
- ☑️ Last Name
- ☑️ Email
- ☑️ Phone
- ☑️ Account ID
- ☑️ Title
- ☑️ Department
- ☑️ Created Date
- ☑️ Last Modified Date

You can select any fields you need - they'll all be included in the webhook payload.

Click **Save**

### Step 7: Activate the Workflow Rule

1. You'll be returned to the Workflow Rule configuration page
2. Click **Done**
3. On the Workflow Rules list page, find your rule: `Contact Created Webhook`
4. Click **Activate** next to your rule

**Important:** The rule must be activated for it to trigger!

### Step 8: Verify Outbound Message Configuration

1. In Quick Find, type: `Outbound Messages`
2. Click **Outbound Messages**
3. Find your message: `Contact Created Notification`
4. Click on it to view details
5. Verify:
   - Endpoint URL is correct
   - Status shows as Active
   - Selected fields are correct

## Testing the Integration

### Test 1: Create a Test Contact

1. Go to Salesforce homepage
2. Click on **Contacts** tab
3. Click **New**
4. Fill in at least:
   - **Last Name:** Test Contact
   - **Email:** test@example.com
5. Click **Save**

### Test 2: Check Your Local Logs

Switch to your terminal where FastAPI is running. You should see:

```
INFO - Received webhook from 13.108.xxx.xxx
INFO - ================================================================================
INFO - SALESFORCE CONTACT CREATED EVENT
INFO - ================================================================================
INFO - Organization ID: 00D...
INFO - Contact Details:
INFO -   Id: 003...
INFO -   FirstName: Test
INFO -   LastName: Contact
INFO -   Email: test@example.com
```

### Test 3: Verify in Salesforce

Check the Outbound Message queue to ensure messages are being delivered successfully:

1. In Quick Find, type: `Outbound Messages`
2. Click **Outbound Messages**
3. Click on your message name
4. Click **View Outbound Message Queue** link

If messages are in the queue:
- **Success:** No messages (they were delivered successfully)
- **Pending:** Messages waiting to be sent (your endpoint might be down)
- **Failed:** Messages that failed after retries (check your endpoint)

## Advanced Configuration Options

### Using Process Builder (Alternative to Workflow Rules)

Process Builder is a newer tool that can also trigger Outbound Messages:

1. Setup → Quick Find → `Process Builder`
2. Click **New**
3. **Process Name:** `Contact Created Process`
4. **API Name:** Auto-filled
5. **When do you want to start the process?** Select `when a record changes`
6. Click **Save**
7. **Add Object:** Contact
8. **Start the process:** `only when a record is created`
9. Add Criteria: Name it "All Contacts" with conditions = `Formula evaluates to true`, formula = `TRUE`
10. **Immediate Actions → Add Action**
11. **Action Type:** `Send an Outbound Message`
12. **Outbound Message:** Select your existing outbound message or create new
13. **Activate** the process

### Using Flow (Salesforce Flow Builder)

For more complex logic, you can use Flow Builder with Platform Events or HTTP Callouts.

## Troubleshooting

### Webhook not triggering

**Check 1: Is the Workflow Rule active?**
- Setup → Workflow Rules → Verify status is "Active"

**Check 2: Does the Contact meet the criteria?**
- Review your rule criteria
- Test with a Contact that definitely matches

**Check 3: Is your endpoint accessible?**
- Test the ngrok URL in a browser: `https://YOUR-URL.ngrok-free.app/health`
- Should return: `{"status": "healthy"}`

**Check 4: Check the Outbound Message queue**
- Setup → Outbound Messages → [Your Message] → View Outbound Message Queue
- Look for failed or pending messages

### Messages stuck in queue

If messages are not being delivered:

1. **Endpoint is down or unreachable**
   - Verify ngrok is running
   - Verify FastAPI server is running
   - Test the health endpoint

2. **Endpoint returning errors**
   - Check your FastAPI logs for errors
   - Verify SOAP acknowledgment is being sent correctly

3. **Salesforce can't reach your endpoint**
   - Verify URL is HTTPS
   - Check firewall rules
   - Verify ngrok tunnel is active

### Retrying failed messages

Salesforce will automatically retry failed messages for up to 24 hours. To manually retry:

1. Navigate to the Outbound Message queue
2. Find the failed message
3. Click on the message ID
4. Click **Retry** button

### URL changed (ngrok restart)

If you restart ngrok, you'll get a new URL:

1. Copy the new ngrok URL
2. Setup → Outbound Messages
3. Click on your message
4. Click **Edit**
5. Update the **Endpoint URL** with the new ngrok URL
6. Click **Save**

## Security Best Practices

### For Production Use

1. **Use a stable domain** (not ngrok)
   - Deploy to a cloud service (AWS, Azure, Heroku, etc.)
   - Use your own domain with SSL certificate

2. **Enable Organization ID validation**
   - Set `SALESFORCE_ORG_ID` in your `.env` file
   - Find your Org ID: Setup → Company Information

3. **Implement IP whitelisting**
   - Salesforce publishes IP ranges
   - Implement validation in `app/security.py`

4. **Use HTTPS only**
   - Never use HTTP endpoints

5. **Monitor the queue**
   - Set up alerts for failed messages
   - Regularly check the Outbound Message queue

## Additional Resources

- [Salesforce Outbound Messaging Documentation](https://developer.salesforce.com/docs/atlas.en-us.api.meta/api/sforce_api_om_outboundmessaging.htm)
- [Workflow Rules Documentation](https://help.salesforce.com/s/articleView?id=sf.workflow_rules_new.htm)
- [Salesforce IP Ranges](https://help.salesforce.com/s/articleView?id=000382213)

## Next Steps

Once you have the basic integration working:

1. Add custom business logic in `app/main.py`
2. Store contacts in a database
3. Integrate with other systems
4. Add error handling and retry logic
5. Deploy to a production environment
6. Set up monitoring and alerts

---

# Part 2: Platform Events (Pub/Sub API) Setup

## Overview

The Salesforce Pub/Sub API enables real-time event streaming using gRPC. Unlike webhooks, your application connects directly to Salesforce and subscribes to event streams. This implementation uses **Change Data Capture (CDC)** events, which automatically fire when CRM records change.

### Key Differences from Webhooks:

| Feature | Outbound Messages | Platform Events (Pub/Sub API) |
|---------|-------------------|-------------------------------|
| **Protocol** | HTTP webhooks (push) | gRPC streaming (pull) |
| **Network** | Requires public URL (ngrok) | Direct connection (no ngrok) |
| **Format** | SOAP/XML | Avro binary (auto-decoded) |
| **Authentication** | Organization ID (optional) | Session ID from SOAP login |
| **Latency** | Seconds | Sub-second |
| **Setup** | Configure Workflow Rule in UI | Enable CDC + run subscriber |

## Prerequisites

- Salesforce API access enabled for your user
- Security token for your Salesforce user
- Python environment with dependencies installed (grpcio, avro-python3, requests, certifi)
- Environment variables configured in `.envrc`

## Step-by-Step Configuration

### Step 1: Get Your Salesforce Security Token

If you don't have your security token:

1. Log in to Salesforce
2. Click on your profile picture (top right)
3. Select **Settings**
4. In the left sidebar, under **My Personal Information**, click **Reset My Security Token**
5. Click **Reset Security Token**
6. Check your email - Salesforce will send you a new security token
7. Copy the token from the email

### Step 2: Configure Environment Variables

Edit your `.envrc` file (or `.env`) with your Salesforce credentials:

```bash
export SALESFORCE_USERNAME="your_username@example.com"
export SALESFORCE_PASSWORD="your_password"
export SALESFORCE_SECURITY_TOKEN="your_security_token_from_email"
export SALESFORCE_INSTANCE_URL="https://your-instance.my.salesforce.com"
```

**Finding your instance URL:**
- Look at your Salesforce URL when logged in
- Examples:
  - `https://yourcompany.my.salesforce.com`
  - `https://yourcompany.lightning.force.com`
  - `https://yourcompany--sandbox.my.salesforce.com` (for sandboxes)

**Load the environment variables:**
```bash
source .envrc
```

### Step 3: Enable Change Data Capture for Contact

Change Data Capture must be enabled for the objects you want to monitor.

1. Log in to Salesforce
2. Click on the **Setup** gear icon (top right)
3. In the Quick Find box, type: `Change Data Capture`
4. Click on **Change Data Capture** under Integrations

5. **Select Contact:**
   - In the "Available Entities" list on the left, find **Contact**
   - Click **Contact** to select it
   - Click the arrow button (▶) to move it to "Selected Entities" on the right

6. You can also select which fields to track (optional):
   - By default, all fields are tracked
   - To customize: Click **Contact** in Selected Entities
   - Select specific fields you want to track changes for

7. Click **Save**

**Important:** Changes take effect immediately. From now on, any Create/Update/Delete/Undelete operations on Contact records will generate Change Data Capture events.

### Step 4: Verify API Access

Ensure your user has API access:

1. Setup → Quick Find → **Users**
2. Find your user and click on the name
3. Scroll down to **System Information**
4. Verify **API Enabled** shows `true`

If API is not enabled:
1. Go to Setup → Quick Find → **Permission Sets** or **Profiles**
2. Find your user's profile
3. Ensure "API Enabled" permission is checked

### Step 5: Run the Platform Events Subscriber

Now you're ready to run the subscriber:

```bash
# Make sure environment variables are loaded
source .envrc

# Run the subscriber
poetry run python -m platform_events.platform_events
```

**What happens when you run it:**

1. **SOAP Authentication:** Connects to Salesforce SOAP API to log in
2. **Parse Response:** Extracts `sessionId`, `instanceUrl`, and `tenantId` from XML
3. **gRPC Connection:** Opens secure gRPC connection to `api.pubsub.salesforce.com:7443`
4. **Subscribe:** Subscribes to `/data/ContactChangeEvent` topic
5. **Listen:** Waits for events (prints "The subscription is active" periodically)
6. **Process Events:** When Contact changes occur, decodes Avro payload and logs JSON

**Expected Initial Output:**

```
Subscribing to /data/ContactChangeEvent
[ Nov 05, 2025 2:30PM PST ] The subscription is active.
[ Nov 05, 2025 2:32PM PST ] The subscription is active.
```

This means it's working! It will continue running and listening for events.

## Testing the Integration

### Test 1: Create a New Contact

1. Keep the subscriber running in your terminal
2. In Salesforce, go to **Contacts** tab
3. Click **New**
4. Fill in:
   - First Name: Test
   - Last Name: User
   - Email: test@example.com
5. Click **Save**

### Test 2: Check Your Terminal

You should immediately see:

```
Number of events received:  1
Got an event! {
  "ChangeEventHeader": {
    "entityName": "Contact",
    "recordIds": ["0033t00000EXAMPLE"],
    "changeType": "CREATE",
    "changeOrigin": "com/salesforce/api/soap/59.0",
    "transactionKey": "00000000-0000-0000-0000-000000000000",
    "sequenceNumber": 1,
    "commitNumber": 12345678901234,
    "commitTimestamp": 1699200000000,
    "commitUser": "0053t00000A3G1iAAF"
  },
  "FirstName": "Test",
  "LastName": "User",
  "Email": "test@example.com",
  "Phone": null,
  "Id": "0033t00000EXAMPLE"
}
```

### Test 3: Update the Contact

1. In Salesforce, click on the Contact you just created
2. Click **Edit**
3. Change the **Phone** field: `555-1234`
4. Click **Save**

### Test 4: Check Terminal Again

You should see another event:

```
Number of events received:  1
Got an event! {
  "ChangeEventHeader": {
    "entityName": "Contact",
    "recordIds": ["0033t00000EXAMPLE"],
    "changeType": "UPDATE",
    "changedFields": ["Phone"],
    ...
  },
  "Phone": "555-1234",
  "Id": "0033t00000EXAMPLE"
}
```

Notice:
- `changeType` is now `UPDATE` (not `CREATE`)
- `changedFields` array shows which fields were modified
- Only changed fields + ID are included in UPDATE events

## Understanding Change Event Types

The `ChangeEventHeader.changeType` field indicates what happened:

- **CREATE**: New record was created
- **UPDATE**: Existing record was modified
- **DELETE**: Record was deleted
- **UNDELETE**: Deleted record was restored

## Customizing the Subscriber

### Subscribe to Different Objects

To monitor other objects, edit `platform_events/platform_events.py`:

```python
# Change this line (around line 67):
topic = "/data/ContactChangeEvent"

# To one of these:
topic = "/data/AccountChangeEvent"      # For Account changes
topic = "/data/OpportunityChangeEvent"  # For Opportunity changes
topic = "/data/LeadChangeEvent"         # For Lead changes
topic = "/data/CaseChangeEvent"         # For Case changes
# ... or any object with CDC enabled
```

**Remember:** You must enable Change Data Capture for that object in Salesforce Setup first!

### Subscribe to Custom Objects

For custom objects, the pattern is:

```python
topic = "/data/YourCustomObject__ChangeEvent"
```

Example: If your custom object is `Invoice__c`:
```python
topic = "/data/Invoice__ChangeEvent"
```

### Subscribe to Multiple Topics

To subscribe to multiple event streams, you'll need to either:

1. **Run multiple processes** (one per topic)
2. **Modify the code** to use multiple subscriptions (advanced)

## Troubleshooting

### Authentication Errors

**Error:** `SOAP login failed` or `401 Unauthorized`

**Solution:**
1. Verify username is correct: `echo $SALESFORCE_USERNAME`
2. Verify password is correct
3. Reset security token and update `.envrc`
4. Reload variables: `source .envrc`
5. For sandboxes, make sure you're using the sandbox instance URL

### No Events Received

**Symptom:** Shows "The subscription is active" but no events when you change Contacts

**Solutions:**

1. **Verify CDC is enabled:**
   - Setup → Change Data Capture
   - Contact should be in "Selected Entities"

2. **Check replay preset:**
   - The code uses `ReplayPreset.LATEST` (only new events)
   - Past events won't be replayed
   - Make a NEW change after starting the subscriber

3. **Verify which fields are tracked:**
   - Setup → Change Data Capture → Contact
   - Check if the fields you're changing are tracked

4. **Check for filters:**
   - Some fields don't trigger CDC (e.g., system fields)
   - Try changing a standard field like FirstName or Email

### Connection Errors

**Error:** `grpc._channel._InactiveRpcError` or connection timeout

**Solutions:**

1. **Check network:**
   - Verify you can reach `api.pubsub.salesforce.com:7443`
   - Test with: `telnet api.pubsub.salesforce.com 7443`

2. **Firewall/Proxy:**
   - Ensure outbound gRPC connections are allowed
   - Port 7443 must be open

3. **SSL/TLS issues:**
   - Verify `certifi` package is installed: `poetry show certifi`
   - Try: `poetry install` to reinstall dependencies

### Session Expired

**Error:** Session expired after running for 2 hours

**Solution:**
- Salesforce sessions expire after a period of time (default 2 hours)
- The current implementation doesn't handle session refresh
- **Workaround:** Restart the subscriber
- **Better solution:** Implement session refresh logic (advanced)

### XML Parsing Errors

**Error:** `xml.etree.ElementTree.ParseError`

**Solution:**
1. Check SOAP response by uncommenting line 39 in `platform_events.py`:
   ```python
   print(res.content)  # Uncomment to see SOAP response
   ```
2. Verify credentials are correct
3. Check if your org has special authentication requirements (SSO, IP restrictions)

## Advanced Topics

### Replay Events

To replay past events instead of only receiving new ones:

Edit `platform_events/platform_events.py` (around line 71):

```python
# Current (only new events):
replay_preset = pb2.ReplayPreset.LATEST

# Change to (all events from 24 hours ago):
replay_preset = pb2.ReplayPreset.EARLIEST
```

**Replay Options:**
- `LATEST`: Only new events (default)
- `EARLIEST`: All events from the last 24 hours
- `CUSTOM`: Replay from specific replay ID (requires storing replay IDs)

### Storing Replay IDs

The code captures `latest_replay_id` but doesn't persist it. To implement replay ID storage:

1. Save `latest_replay_id` to a file or database after each event
2. On restart, read the saved replay ID
3. Use `ReplayPreset.CUSTOM` with the saved replay ID

This enables exactly-once processing and recovery after crashes.

### Batch Processing

To request multiple events at once:

```python
# Change num_requested (line 73):
num_requested = 1   # Current (one event at a time)
num_requested = 10  # Request up to 10 events per batch
```

This can improve throughput for high-volume scenarios.

## Security Best Practices

### For Production Use

1. **Secure Credential Storage:**
   - Never commit `.envrc` or `.env` to version control
   - Use secrets management (AWS Secrets Manager, HashiCorp Vault, etc.)
   - Rotate passwords and security tokens regularly

2. **Dedicated Integration User:**
   - Create a dedicated Salesforce user for the integration
   - Assign minimal required permissions
   - Use a profile with "API Only" access

3. **Connection Security:**
   - The connection uses TLS/SSL (encrypted)
   - Verify certificate validation is enabled (it is by default)
   - Don't disable SSL verification in production

4. **Error Handling:**
   - Implement retry logic for transient failures
   - Add dead letter queue for failed events
   - Set up monitoring and alerting

5. **Session Management:**
   - Implement automatic session refresh
   - Handle session expiration gracefully
   - Monitor authentication failures

## Additional Resources

- [Salesforce Pub/Sub API Guide](https://developer.salesforce.com/docs/platform/pub-sub-api/guide/intro.html)
- [Change Data Capture Developer Guide](https://developer.salesforce.com/docs/atlas.en-us.change_data_capture.meta/change_data_capture/cdc_intro.htm)
- [Platform Events Documentation](https://developer.salesforce.com/docs/atlas.en-us.platform_events.meta/platform_events/)
- [gRPC Python Documentation](https://grpc.io/docs/languages/python/)
- [Apache Avro](https://avro.apache.org/docs/)

## Next Steps for Platform Events

Once you have the basic integration working:

1. **Add business logic** to process events (database storage, notifications, etc.)
2. **Implement replay ID persistence** for exactly-once processing
3. **Add error handling and retry logic**
4. **Subscribe to additional objects** (Account, Opportunity, custom objects)
5. **Implement session refresh** to run indefinitely
6. **Add monitoring and alerting** for connection issues
7. **Deploy to production** with proper credential management

---

## Questions or Issues?

If you encounter issues:

**For Outbound Messages:**
1. Check the FastAPI logs for errors
2. Review the Outbound Message queue in Salesforce
3. Verify all URLs and configurations
4. Test the endpoint manually with curl or Postman
5. Ensure ngrok tunnel is active and URL is correct

**For Platform Events:**
1. Check terminal output for authentication errors
2. Verify environment variables are loaded: `env | grep SALESFORCE`
3. Test SOAP login manually to verify credentials
4. Confirm Change Data Capture is enabled for the object
5. Make sure you're making changes AFTER starting the subscriber
6. Check network connectivity to `api.pubsub.salesforce.com:7443`
