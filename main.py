import datetime
import re
import sys

import yaml
import requests

with open("config.yaml") as stream:
    config = yaml.safe_load(stream)


def parse_sms(sms: str, originating_address: str):
    print(sms)
    parts = sms.split("\n")

    destination_address: str = ""
    service_center_timestamp: str = ""
    message_reference: str = ""
    text_message: str = ""

    for part in parts:
        if part.startswith("da="):
            destination_address = part.split("da=")[1]

            if re.match(config['regex'], destination_address):
                print("Forwarding to foreign SMSC!")
            else:
                return

            if destination_address.startswith("00"):
                destination_address = "+" + destination_address[2:]
        elif part.startswith("scts="):
            service_center_timestamp = part.split("scts=")[1]
        elif part.startswith("mr="):
            message_reference = part.split("mr=")[1]
        elif part.startswith("ud="):  # It was originally encoded in GSM-7 alphabet
            text_message = part[3:]
    print("parse_sms", originating_address, destination_address, service_center_timestamp, message_reference, text_message)

    headers = {
        'X-Auth-Key': config['key'],
        'X-Originating-Address': originating_address,
        'X-Destination-Address': destination_address,
        'X-Message-Reference': str(message_reference),
        'X-Service-Centre-Time-Stamp': service_center_timestamp,
        'X-Text-Message': text_message,
    }
    requests.post(config['url'] + '?key=' + config['key'], headers=headers)


if len(sys.argv) > 2:
    sms_path = sys.argv[1]
    originating_address = sys.argv[2]
    f = open(sms_path)
    parse_sms(f.read(), originating_address)
