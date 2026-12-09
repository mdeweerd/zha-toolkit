# Tests

Run the test suite with a virtualenv that has the test requirements
(`requirements_test.txt`) installed:

```bash
python -m venv /tmp/zha-venv
/tmp/zha-venv/bin/pip install -r requirements_test.txt pytest
/tmp/zha-venv/bin/python -m pytest tests/ -q
```

## Caveats

- `pytest-homeassistant-custom-component>=0.13.375` (pinned in
  `requirements_test.txt`) requires Python >= 3.14. On Python 3.13, install
  an older release instead, e.g.
  `pytest-homeassistant-custom-component==0.13.316`.
- `tests/conftest.py` re-registers the phacc `hass` fixture as a
  `pytest_asyncio.fixture` because `setup.cfg` sets `asyncio_mode=strict`,
  and overrides two phacc autouse fixtures (`enable_event_loop_debug`,
  `verify_cleanup`) with no-ops: upstream they call
  `asyncio.get_event_loop()`, which raises on Python 3.13 when no loop is
  set / after the test loop closed. Side effect: phacc's cleanup
  verification is skipped.
- `custom_components/zha_toolkit/__init__.py` and `utils.py` fall back to
  `ZHAGateway = Any` / `zha = None` when `homeassistant.components.zha`
  cannot be imported (minimal test environments). `ZHAGateway` is only used
  for type annotations, so production behavior is unchanged; the full ZHA
  stack is present in a real Home Assistant install.
