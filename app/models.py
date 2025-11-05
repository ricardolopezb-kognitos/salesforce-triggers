"""
Pydantic models for Salesforce webhook payloads.

Supports both:
- Outbound Messages (SOAP/XML) - Legacy workflow-based webhooks
- Data Actions (JSON) - Modern Data Cloud event-driven webhooks
"""
from typing import Optional, Any, Dict, List
from pydantic import BaseModel, Field


class SalesforceContact(BaseModel):
    """Model representing a Salesforce Contact from webhook payload."""
    Id: Optional[str] = None
    FirstName: Optional[str] = None
    LastName: Optional[str] = None
    Email: Optional[str] = None
    Phone: Optional[str] = None
    AccountId: Optional[str] = None
    Title: Optional[str] = None
    Department: Optional[str] = None
    CreatedDate: Optional[str] = None
    LastModifiedDate: Optional[str] = None

    # Add any other fields you want to capture from Salesforce
    # Salesforce will send all fields you configure in the Outbound Message

    class Config:
        # Allow extra fields from Salesforce that aren't explicitly defined
        extra = "allow"


class OutboundMessageNotification(BaseModel):
    """Model for the complete Salesforce Outbound Message notification."""
    OrganizationId: str
    ActionId: str
    SessionId: Optional[str] = None
    EnterpriseUrl: Optional[str] = None
    PartnerUrl: Optional[str] = None
    Notification: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        extra = "allow"


class WebhookResponse(BaseModel):
    """Response model for webhook endpoint."""
    success: bool
    message: str
    contact_id: Optional[str] = None


# Data Cloud Data Actions Models

class DataActionEvent(BaseModel):
    """
    Model for Salesforce Data Cloud Data Actions webhook events.

    Data Actions send JSON payloads when Change Data Capture events occur
    on Data Model Objects or Calculated Insights in Data Cloud.

    Since the exact structure can vary based on the Data Action configuration,
    this model is flexible and accepts any JSON structure.
    """
    # Common fields that might be present (based on typical CDC patterns)
    event_type: Optional[str] = Field(None, alias="eventType")
    object_type: Optional[str] = Field(None, alias="objectType")
    record_id: Optional[str] = Field(None, alias="recordId")
    timestamp: Optional[str] = None

    # Flexible data container for the actual payload
    data: Optional[Dict[str, Any]] = None
    changes: Optional[List[Dict[str, Any]]] = None

    class Config:
        # Allow any additional fields from Salesforce
        extra = "allow"
        # Support both camelCase and snake_case
        populate_by_name = True


class DataActionResponse(BaseModel):
    """Response model for Data Actions webhook endpoint."""
    success: bool
    message: str
    event_type: Optional[str] = None
    timestamp: Optional[str] = None
