import grpc
import requests
import threading
import io
import pubsub_api_pb2 as pb2
import pubsub_api_pb2_grpc as pb2_grpc
import avro.schema
import avro.io
import time
import certifi
import json
import xml.etree.ElementTree as ET
import os

semaphore = threading.Semaphore(1)
latest_replay_id = None

with open(certifi.where(), 'rb') as f:
    creds = grpc.ssl_channel_credentials(f.read())
with grpc.secure_channel('api.pubsub.salesforce.com:7443', creds) as channel:
    # All of the code in the rest of the tutorial will go inside this block.
    # Make sure that the indentation of the new code you add starts from this comment’s block.

    username = os.getenv('SALESFORCE_USERNAME')
    password = os.getenv('SALESFORCE_PASSWORD')
    security_token = os.getenv('SALESFORCE_SECURITY_TOKEN')
    instance_url = os.getenv('SALESFORCE_INSTANCE_URL')
    url = f'{instance_url}/services/Soap/u/59.0/'
    headers = {'content-type': 'text/xml', 'SOAPAction': 'login'}
    xml = f"""<soapenv:Envelope xmlns:soapenv='http://schemas.xmlsoap.org/soap/envelope/'
    xmlns:xsi='http://www.w3.org/2001/XMLSchema-instance'
    xmlns:urn='urn:partner.soap.sforce.com'><soapenv:Body>
    <urn:login>
    <urn:username><![CDATA[{username}]]></urn:username>
    <urn:password><![CDATA[{password}{security_token}]]></urn:password>
    </urn:login></soapenv:Body></soapenv:Envelope>"""
    res = requests.post(url, data=xml, headers=headers, verify=False)
    #Optionally, print the content field returned
    #print(res.content)
    
    # Parse the XML response
    root = ET.fromstring(res.content)
    
    # Define namespaces for parsing
    namespaces = {
        'soapenv': 'http://schemas.xmlsoap.org/soap/envelope/',
        'urn': 'urn:partner.soap.sforce.com'
    }
    
    # Extract sessionId
    sessionid = root.find('.//urn:sessionId', namespaces).text
    
    # Extract serverUrl and get the instance URL (first part ending in .com)
    server_url = root.find('.//urn:serverUrl', namespaces).text
    instanceurl = server_url.split('/services')[0]  # Get everything before '/services'
    
    # Extract organizationId (tenantId)
    tenantid = root.find('.//urn:organizationId', namespaces).text
    
    # Create the authmetadata tuple
    authmetadata = (('accesstoken', sessionid),
                    ('instanceurl', instanceurl),
                    ('tenantid', tenantid))
    
    stub = pb2_grpc.PubSubStub(channel)

    topic = "/data/ContactChangeEvent"
    
    def fetchReqStream(topic):
        while True:
            semaphore.acquire()
            yield pb2.FetchRequest(
                topic_name = topic,
                replay_preset = pb2.ReplayPreset.LATEST,
                num_requested = 1)

    def decode(schema, payload):
        schema = avro.schema.parse(schema)
        buf = io.BytesIO(payload)
        decoder = avro.io.BinaryDecoder(buf)
        reader = avro.io.DatumReader(schema)
        ret = reader.read(decoder)
        return ret

    print('Subscribing to ' + topic)
    substream = stub.Subscribe(fetchReqStream(topic),
            metadata=authmetadata)
    for event in substream:
        if event.events:
            semaphore.release()
            print("Number of events received: ", len(event.events))
            payloadbytes = event.events[0].event.payload
            schemaid = event.events[0].event.schema_id
            schema = stub.GetSchema(
                    pb2.SchemaRequest(schema_id=schemaid),
                    metadata=authmetadata).schema_json
            decoded = decode(schema, payloadbytes)
            print("Got an event!", json.dumps(decoded))
        else:
            print("[", time.strftime('%b %d, %Y %l:%M%p %Z'),
            "] The subscription is active.")
        latest_replay_id = event.latest_replay_id