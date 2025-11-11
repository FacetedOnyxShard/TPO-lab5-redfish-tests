import requests
from requests.auth import HTTPBasicAuth
import os
from dotenv import load_dotenv
import json
import pytest

load_dotenv()

class TestOpenBmcRedfishAPI:
  BASE_URL = 'https://localhost:2443/redfish/v1'
  SESSION_URL = F'{BASE_URL}/SessionService/Sessions'
  SYSTEM_URL = F'{BASE_URL}/Systems/system'
  POWER_URL = F'{SYSTEM_URL}/Actions/ComputerSystem.Reset'
  USERNAME = os.getenv('USERNAME')
  PASSWORD = os.getenv('PASSWORD')
  VALID_CREDENTIALS = {"UserName": USERNAME, "Password": PASSWORD}

  def get_response_with_token(self):
    response = requests.post(
      self.SESSION_URL,
      json=self.VALID_CREDENTIALS,
      verify=False,
    )
    return response

  @pytest.fixture(scope="session")
  def redfish_session(self):
    session = requests.Session()
    session.auth = (self.USERNAME, self.PASSWORD)
    session.verify = False

    session_token = self.get_response_with_token().headers['X-Auth-Token']
    session.headers.update({'X-Auth-Token': session_token})

    yield session

    session.close()

  def test_success_auth(self):
    response = self.get_response_with_token()

    assert 'X-Auth-Token' in response.headers, "Токен сессии не получен"

    session_token = response.headers['X-Auth-Token']

    assert response.status_code in [200, 201], "Статус код не 200"
    assert len(session_token) > 0, "Токен сессии пустой"
  
  def test_get_system_info(self, redfish_session):
    response = redfish_session.get(self.SYSTEM_URL)

    data = response.json()

    assert response.status_code in [200, 201], "Статус код не 200"

    assert "Status" in data
    assert "PowerState" in data

  # def test_poweronoff(self, redfish_session):
  #   response = redfish_session.post(
  #     self.POWER_URL,
  #     json = {"ResetType":"On"},
  #     verify = False,
  #   )

  #   assert response.status_code == 202, "Статус код не 202"

  #   assert response.get("PowerState") == "On"