import requests
from requests.auth import HTTPBasicAuth
import os
from dotenv import load_dotenv
import json
import pytest
import time
import subprocess
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

log_dir = os.path.dirname(os.path.abspath(__file__))
log_file = os.path.join(log_dir, 'redfish_test.log')

file_handler = logging.FileHandler(log_file, mode='w')
file_handler.setLevel(logging.INFO)

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

formatter = logging.Formatter('%(asctime)s - %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

load_dotenv()

BASE_URL = 'https://localhost:2443/redfish/v1'
SESSION_URL = F'{BASE_URL}/SessionService/Sessions'
SYSTEM_URL = F'{BASE_URL}/Systems/system'
POWER_URL = F'{SYSTEM_URL}/Actions/ComputerSystem.Reset'
USERNAME = os.getenv('USERNAME')
PASSWORD = os.getenv('PASSWORD')
VALID_CREDENTIALS = {"UserName": USERNAME, "Password": PASSWORD}

def get_auth_token():
  logger.info("Получение токена...")
  response = requests.post(
    SESSION_URL,
    json=VALID_CREDENTIALS,
    verify=False,
  )
  data = response.json()
  token = data.get('X-Auth-Token')
  logger.info("Токен получен успешно")
  return token

@pytest.fixture(scope="session")
def redfish_session():
  logger.info("Создание сессии...")
  session = requests.Session()
  session.auth = (USERNAME, PASSWORD)
  session.verify = False

  session_token = get_auth_token()
  session.headers.update({'X-Auth-Token': session_token})
  logger.info("Сессия создана успешно")

  yield session

  session.close()
  logger.info("Сессия закрыта")

def get_system_data(redfish_session):
  try:
    response = redfish_session.get(SYSTEM_URL)
    data = response.json()
    return data
  except Exception as e:
    logger.error(f"Не удалось получить данные о системе: {e}")
    pass

def test_success_auth():
  logger.info("Отправка запроса на аутентификацию...")
  response = requests.post(
    SESSION_URL,
    json=VALID_CREDENTIALS,
    verify=False,
  )

  data = response.headers
  session_token = data.get('X-Auth-Token')

  assert response.status_code in [200, 201], "Статус код не 200"

  logger.info("Аутентификация прошла успешно")
  
  assert session_token is not None, "Токен сессии не получен"
  assert len(session_token) > 0, "Токен сессии пустой"

  logger.info("Токен получен")


def test_get_system_info(redfish_session):
  logger.info("Тест получения информации о системе...")

  try:
    response = redfish_session.get(SYSTEM_URL)
    data = response.json()
    assert response.status_code in [200, 201], "Статус код не 200"
    assert "Status" in data, "Нет поля Status у ответа"
    assert "PowerState" in data, "Нет поля PowerState у ответа"
    logger.info("Тест получения информации о системе пройден")
  except Exception as e:
    logger.error(f"Ошибка при получении информации о системе: {e}")
    pytest.fail(f"Не удалось выполнить GET запрос по этому URL: {SYSTEM_URL}")


def test_poweronoff(redfish_session):
  logger.info("Тест включения сервера...")
  response = redfish_session.post(
    POWER_URL,
    json={"ResetType": "On"},
  )

  state_changed = 0

  start_time = time.time()
  current_time = time.time()

  timeout = 30
  logger.info(f"Начало timeout для получения PowerState длительностью {timeout} сек.")
  while current_time - start_time < timeout:
    new_state = get_system_data(redfish_session).get('PowerState')
    if new_state != "Off":
      state_changed = 1
      break
    
    time.sleep(1)
    current_time = time.time()

  assert response.status_code in [200, 201, 202, 204], "Статус код не 200"
  assert state_changed == 1, "Состояние не изменилось"
  logger.info("Тест включения сервера прошел успешно")
