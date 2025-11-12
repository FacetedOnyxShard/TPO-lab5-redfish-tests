import requests
from requests.auth import HTTPBasicAuth
import os
from dotenv import load_dotenv
import json
import pytest
import time

load_dotenv()

BASE_URL = 'https://localhost:2443/redfish/v1'
SESSION_URL = F'{BASE_URL}/SessionService/Sessions'
SYSTEM_URL = F'{BASE_URL}/Systems/system'
POWER_URL = F'{SYSTEM_URL}/Actions/ComputerSystem.Reset'
USERNAME = os.getenv('USERNAME')
PASSWORD = os.getenv('PASSWORD')
VALID_CREDENTIALS = {"UserName": USERNAME, "Password": PASSWORD}

def get_auth_token():
  response = requests.post(
    SESSION_URL,
    json=VALID_CREDENTIALS,
    verify=False,
  )
  data = response.json()
  return data.get('X-Auth-Token')

@pytest.fixture(scope="session")
def redfish_session():
  session = requests.Session()
  session.auth = (USERNAME, PASSWORD)
  session.verify = False

  session_token = get_auth_token()
  session.headers.update({'X-Auth-Token': session_token})

  yield session

  session.close()

def test_success_auth():
  response = requests.post(
    SESSION_URL,
    json=VALID_CREDENTIALS,
    verify=False,
  )

  data = response.headers
  session_token = data.get('X-Auth-Token')

  assert response.status_code in [200, 201], "Статус код не 200"
  
  assert session_token is not None, "Токен сессии не получен"
  assert len(session_token) > 0, "Токен сессии пустой"

def get_system_data(redfish_session):
  response = redfish_session.get(SYSTEM_URL)
  data = response.json()
  return data

def test_get_system_info(redfish_session):
  response = redfish_session.get(SYSTEM_URL)
  data = response.json()

  assert response.status_code in [200, 201], "Статус код не 200"

  assert "Status" in data
  assert "PowerState" in data

def test_poweronoff(redfish_session):
  current_state = get_system_data(redfish_session).get('PowerState')

  response = redfish_session.post(
    POWER_URL,
    json={"ResetType": "On"},
  )

  state_changed = 0

  start_time = time.time()
  current_time = time.time()

  while current_time - start_time < 30:
    new_state = get_system_data(redfish_session).get('PowerState')
    if new_state != "Off":
      state_changed = 1
      break
    
    time.sleep(1)
    current_time = time.time()

  assert response.status_code in [200, 201, 202, 204], "Статус код не 200"
  assert state_changed == 1, "Состояние не изменилось"

