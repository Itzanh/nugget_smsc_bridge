import datetime
import time
from os import path
from random import random

from flask import Flask, request
import yaml

with open("config.yaml") as stream:
    config = yaml.safe_load(stream)

app = Flask(__name__)


@app.route('/wh', methods=['POST'])
def webhook():
    if not 'X-Auth-Key' in request.headers or request.headers['X-Auth-Key'] != config['key']:
        return "API Key not valid", 401  # Unauthorized

    if ('X-Originating-Address' not in request.headers or len(request.headers['X-Originating-Address']) == 0
        or 'X-Destination-Address' not in request.headers or len(request.headers['X-Destination-Address']) == 0
        or 'X-Message-Reference' not in request.headers or len(request.headers['X-Message-Reference']) == 0) or not request.headers['X-Message-Reference'].isdigit():
        return "The headers X-Originating-Address, X-Destination-Address and X-Message-Reference are required.", 400  # Bad request

    if 'X-Service-Centre-Time-Stamp' in request.headers and len(request.headers['X-Service-Centre-Time-Stamp']) > 0:
        service_center_timestamp = request.headers['X-Service-Centre-Time-Stamp']
    else:
        return "The X-Service-Centre-Time-Stamp header is required.", 400  # Bad request

    originating_address = request.headers['X-Originating-Address']
    destination_address = request.headers['X-Destination-Address']
    message_reference = int(request.headers['X-Message-Reference'])
    data_coding_scheme = int(request.headers['X-Data-Coding-Scheme'])
    user_data = request.headers['X-User-Data']  # Already in hex!

    originating_address = originating_address.replace('+', '00')

    # Generate MTTX SMS file message
    mttx_sms = """oa={0}
dcs={1}
ud#{2}
scts={3}
mr={4}
pid=2
""".format(originating_address, data_coding_scheme, user_data.upper(), service_center_timestamp, message_reference)

    with open(path.join(config['mttx_path'], str(random())), "w") as text_file:
        text_file.write(mttx_sms)

    # Generate the SIP Call (CRLF on this one)
    sip_call = """Channel: PJSIP/{0}
Callerid: SMS <900716801>
Application: SMS
Data: {0},s
MaxRetries: 100
RetryTime: 30
WaitTime: 10
""".format(destination_address)

    timestamp_ns = time.time_ns()
    sip_call_name = "smsq.mttx.{0}.{1}".format(destination_address, timestamp_ns)
    with open(path.join(config['outgoing_path'], sip_call_name), "w") as text_file:
        text_file.write(sip_call)

    return "OK"


if __name__ == "__main__":
    app.run(debug=True, host=config['host'], port=config['port'])
