"""
Security and validation utilities for Salesforce webhook requests.
"""
import os
from typing import Optional


def validate_organization_id(org_id: str) -> bool:
    """
    Validate that the Organization ID matches your expected Salesforce org.

    Args:
        org_id: The Organization ID from the Salesforce webhook payload

    Returns:
        True if valid, False otherwise
    """
    expected_org_id = os.getenv("SALESFORCE_ORG_ID")

    # If no org ID is configured, skip validation (for development)
    if not expected_org_id:
        return True

    return org_id == expected_org_id


def create_soap_acknowledgment(success: bool = True) -> str:
    """
    Create a SOAP acknowledgment response for Salesforce Outbound Messages.

    Salesforce expects a specific SOAP response to acknowledge receipt.
    If you don't send this, Salesforce will retry the webhook.

    Args:
        success: Whether the webhook was processed successfully

    Returns:
        SOAP XML response string
    """
    ack_value = "true" if success else "false"
    
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/">
  <soapenv:Body>
    <notificationsResponse xmlns="http://soap.sforce.com/2005/09/outbound">
      <Ack>{ack_value}</Ack>
    </notificationsResponse>
  </soapenv:Body>
</soapenv:Envelope>"""


def validate_salesforce_ip(client_ip: str) -> bool:
    """
    Optional: Validate that the request comes from a known Salesforce IP range.

    For production use, you should implement IP whitelisting based on:
    https://help.salesforce.com/s/articleView?id=000382213

    Args:
        client_ip: The client's IP address

    Returns:
        True if valid (currently always returns True for POC)
    """
    # TODO: Implement actual IP validation for production
    # Salesforce publishes their IP ranges that you can whitelist
    return True


# Data Cloud Data Actions Security

def validate_data_action_secret(provided_secret: Optional[str]) -> bool:
    """
    Validate the secret key for Data Cloud Data Actions webhooks.

    Data Actions requires a secret key that you generate when creating
    the webhook target in Data Cloud. This secret should be sent in
    the request header for authentication.

    For POC purposes, this does simple token comparison. For production,
    consider implementing HMAC signature verification.

    Args:
        provided_secret: The secret from the webhook request header

    Returns:
        True if valid, False otherwise
    """
    expected_secret = os.getenv("SALESFORCE_DATA_ACTION_SECRET")

    # If no secret is configured, skip validation (for development)
    if not expected_secret:
        return True

    # Simple token comparison
    if not provided_secret:
        return False

    return provided_secret == expected_secret
