import pytest

from utils.browser import (
	_extract_refresh_auth,
	_parse_user_self_response,
	save_login_screenshot,
	take_pending_screenshots,
)


class FakeResponse:
	def __init__(self, payload=None, *, status=200, url='https://anyrouter.top/api/user/self', error=None):
		self.payload = payload
		self.status = status
		self.url = url
		self.headers = {'content-type': 'application/json; charset=utf-8'}
		self.error = error

	async def json(self):
		if self.error:
			raise self.error
		return self.payload

	async def text(self):
		raise AssertionError('Raw response text must never be read for diagnostics')


@pytest.mark.asyncio
async def test_user_self_diagnostics_log_shape_without_sensitive_values(monkeypatch, capsys):
	monkeypatch.setenv('DEBUG_MODE', 'true')
	payload = {
		'success': True,
		'message': 'private-message-must-not-be-logged',
		'data': {
			'id': 123,
			'username': 'private-user@example.com',
			'access_token': 'secret-access-token',
		},
	}
	profile = await _parse_user_self_response(FakeResponse(payload))
	output = capsys.readouterr().out

	assert profile == payload['data']
	assert 'endpoint=user-self' in output
	assert 'status=200' in output
	assert 'top_keys=' in output
	assert 'data_keys=' in output
	assert 'private-message-must-not-be-logged' not in output
	assert 'private-user@example.com' not in output
	assert 'secret-access-token' not in output


@pytest.mark.asyncio
async def test_user_self_response_is_parsed_when_debug_is_disabled(monkeypatch, capsys):
	monkeypatch.setenv('DEBUG_MODE', 'false')
	payload = {'success': True, 'data': {'id': 456}}
	profile = await _parse_user_self_response(FakeResponse(payload))

	assert profile == payload['data']
	assert capsys.readouterr().out == ''


@pytest.mark.asyncio
async def test_non_json_response_does_not_log_raw_body(monkeypatch, capsys):
	monkeypatch.setenv('DEBUG_MODE', 'true')
	response = FakeResponse(error=ValueError('private response body content'))
	profile = await _parse_user_self_response(response)
	output = capsys.readouterr().out

	assert profile is None
	assert 'json_parse_error=ValueError' in output
	assert 'private response body content' not in output



class FakePage:
	def __init__(self):
		self.screenshot_args = None

	async def screenshot(self, *, path, full_page, timeout):
		self.screenshot_args = {
			'path': path,
			'full_page': full_page,
			'timeout': timeout,
		}


@pytest.mark.asyncio
async def test_debug_screenshots_require_separate_explicit_opt_in(monkeypatch, tmp_path):
	monkeypatch.setenv('DEBUG_MODE', 'true')
	monkeypatch.setenv('CHECKIN_SCREENSHOT_DIR', str(tmp_path))
	monkeypatch.delenv('CHECKIN_ALLOW_DEBUG_SCREENSHOTS', raising=False)
	page = FakePage()

	assert await save_login_screenshot(page, 'anyrouter', 'account', 'test') is None
	assert page.screenshot_args is None

	monkeypatch.setenv('CHECKIN_ALLOW_DEBUG_SCREENSHOTS', 'true')
	path = await save_login_screenshot(page, 'anyrouter', 'account', 'test')
	assert path is not None
	assert page.screenshot_args['full_page'] is True
	assert take_pending_screenshots() == [path]



def test_successful_newapi_refresh_extracts_user_and_bearer_token():
	payload = {
		'success': True,
		'data': {
			'access_token': 'short-lived-secret-token',
			'token_type': 'Bearer',
			'user': {'id': 789, 'username': 'private@example.com'},
		},
	}
	profile, token, token_type = _extract_refresh_auth(payload)

	assert profile == payload['data']['user']
	assert token == 'short-lived-secret-token'
	assert token_type == 'Bearer'


def test_refresh_response_without_successful_user_is_not_accepted():
	profile, token, token_type = _extract_refresh_auth({
		'success': False,
		'data': {
			'access_token': 'must-not-be-used',
			'user': {'id': 789},
		},
	})

	assert profile is None
	assert token is None
	assert token_type == 'Bearer'


def test_refresh_response_requires_user_identity():
	profile, token, token_type = _extract_refresh_auth({
		'success': True,
		'data': {
			'access_token': 'must-not-be-used',
			'user': {'username': 'private@example.com'},
		},
	})

	assert profile is None
	assert token is None
	assert token_type == 'Bearer'



def test_refresh_response_requires_access_token():
	profile, token, token_type = _extract_refresh_auth({
		'success': True,
		'data': {
			'token_type': 'Bearer',
			'user': {'id': 790},
		},
	})

	assert profile is None
	assert token is None
	assert token_type == 'Bearer'
