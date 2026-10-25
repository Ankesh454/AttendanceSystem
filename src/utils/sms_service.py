import logging
import secrets

import requests

from src.database.config import get_secret

logger = logging.getLogger(__name__)


def send_otp(phone_number):
    api_key = get_secret("FAST2SMS_API_KEY")
    if not api_key:
        logger.warning("OTP delivery is unavailable because the SMS provider is not configured")
        return False, None

    otp = f"{secrets.randbelow(900000) + 100000}"
    url = "https://www.fast2sms.com/dev/bulkV2"
    payload = {
        "route": "q",
        "message": f"Your SnapShot Class password reset OTP is {otp}. Do not share this OTP.",
        "language": "english",
        "flash": 0,
        "numbers": phone_number,
    }
    headers = {"authorization": api_key, "Content-Type": "application/json"}
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        result = response.json()
        if response.status_code == 200 and result.get("return") is True:
            return True, otp
        logger.warning("SMS provider rejected an OTP delivery request (HTTP %s)", response.status_code)
    except (requests.RequestException, ValueError):
        logger.exception("SMS provider OTP request failed")
    return False, None
