"""
FastAPI webhook receiver for Salesforce events.

This service receives:
1. Salesforce Outbound Messages (SOAP/XML) - Contact changes via Workflow Rules
"""
import logging
import json
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Dict, Any

from fastapi import FastAPI, Request, Response, HTTPException, status, Header
from fastapi.responses import PlainTextResponse, JSONResponse
from dotenv import load_dotenv

from app.security import (
    validate_organization_id,
    create_soap_acknowledgment,
    validate_salesforce_ip
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Salesforce Webhook Receiver",
    description="Receives Salesforce Outbound Messages (SOAP/XML)",
    version="1.0.0"
)


def parse_salesforce_xml(xml_content: str) -> Dict[str, Any]:
    """
    Parse Salesforce Outbound Message SOAP/XML payload.

    Args:
        xml_content: Raw XML string from Salesforce

    Returns:
        Dictionary with parsed data including OrganizationId and Contact fields
    """
    # Define namespaces used in Salesforce SOAP messages
    namespaces = {
        'soapenv': 'http://schemas.xmlsoap.org/soap/envelope/',
        'sf': 'http://soap.sforce.com/2005/09/outbound',
        'sobject': 'urn:sobject.enterprise.soap.sforce.com'
    }

    try:
        root = ET.fromstring(xml_content)

        # Extract OrganizationId
        org_id_elem = root.find('.//sf:OrganizationId', namespaces)
        org_id = org_id_elem.text if org_id_elem is not None else None

        # Extract ActionId
        action_id_elem = root.find('.//sf:ActionId', namespaces)
        action_id = action_id_elem.text if action_id_elem is not None else None

        # Extract SessionId
        session_id_elem = root.find('.//sf:SessionId', namespaces)
        session_id = session_id_elem.text if session_id_elem is not None else None

        # Extract Contact (sObject) data
        sobject_elem = root.find('.//sf:sObject', namespaces)
        contact_data = {}

        if sobject_elem is not None:
            # Iterate through all child elements of sObject
            for child in sobject_elem:
                # Remove namespace prefix from tag name
                tag_name = child.tag.split('}')[-1] if '}' in child.tag else child.tag
                contact_data[tag_name] = child.text

        return {
            'OrganizationId': org_id,
            'ActionId': action_id,
            'SessionId': session_id,
            'Object': contact_data
        }

    except ET.ParseError as e:
        logger.error(f"XML parsing error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid XML format: {str(e)}"
        )


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "Salesforce Webhook Receiver",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {"status": "healthy"}


@app.post("/webhooks/salesforce/contact-name-update")
async def contact_name_update_webhook(request: Request):
    """
    Webhook endpoint for Salesforce Contact name update events.

    Salesforce sends Outbound Messages as SOAP/XML POST requests.
    This endpoint:
    1. Receives the XML payload
    2. Parses contact data
    3. Validates the Organization ID
    4. Logs the contact information
    5. Returns SOAP acknowledgment to Salesforce

    Returns:
        SOAP XML acknowledgment response
    """
    # Get client IP for logging/validation
    client_ip = request.client.host
    logger.info(f"Received webhook from {client_ip}")

    # Optional: Validate Salesforce IP (disabled for POC)
    # if not validate_salesforce_ip(client_ip):
    #     logger.warning(f"Request from unauthorized IP: {client_ip}")
    #     raise HTTPException(status_code=403, detail="Forbidden")

    try:
        # Read raw XML body
        xml_content = await request.body()
        xml_string = xml_content.decode('utf-8')

        logger.info("Raw XML payload received:")
        logger.info(xml_string)

        # Parse the XML
        parsed_data = parse_salesforce_xml(xml_string)

        # Validate Organization ID
        org_id = parsed_data.get('OrganizationId')
        if org_id and not validate_organization_id(org_id):
            logger.warning(f"Invalid Organization ID: {org_id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid Organization ID"
            )

        # Extract contact data
        salesforce_object = parsed_data.get('Object', {})

        # Log the contact creation event
        logger.info("=" * 80)
        logger.info("SALESFORCE EVENT")
        logger.info("=" * 80)
        logger.info(f"Organization ID: {org_id}")
        logger.info(f"Action ID: {parsed_data.get('ActionId')}")
        logger.info(f"Session ID: {parsed_data.get('SessionId')}")
        logger.info("\nContact Details:")
        logger.info("-" * 80)

        for key, value in salesforce_object.items():
            logger.info(f"  {key}: {value}")

        logger.info("=" * 80)

        # TODO: Add your custom business logic here
        # Examples:
        # - Store contact in local database
        # - Send notification to Slack/Email
        # - Trigger downstream workflow
        # - Update CRM system
        # - etc.

        # Return SOAP acknowledgment to Salesforce
        soap_response = create_soap_acknowledgment(success=True)

        return Response(
            content=soap_response,
            media_type="text/xml",
            status_code=200
        )

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)

        # Return failure acknowledgment to Salesforce
        soap_response = create_soap_acknowledgment(success=False)

        return Response(
            content=soap_response,
            media_type="text/xml",
            status_code=500
        )
