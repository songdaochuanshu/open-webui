import pytest


@pytest.fixture(scope='module')
def task(tmp_path_factory):
    # Importing task loads the backend configuration and copies static assets.
    data_dir = tmp_path_factory.mktemp('task')
    with pytest.MonkeyPatch.context() as env:
        env.setenv('WEBUI_SECRET_KEY', 'test')
        env.setenv('ENABLE_DB_MIGRATIONS', 'false')
        env.setenv('DATA_DIR', str(data_dir))
        env.setenv('STATIC_DIR', str(data_dir / 'static'))
        from open_webui.utils import task

        yield task


@pytest.mark.parametrize(
    'template, expected',
    [
        ('{{prompt:end:0}}', ''),
        ('{{prompt:end:1}}', 'j'),
        ('{{prompt:end:3}}', 'hij'),
        ('{{prompt:end:100}}', 'abcdefghij'),
        ('{{prompt:middletruncate:0}}', ''),
        ('{{prompt:middletruncate:1}}', 'a'),
        ('{{prompt:middletruncate:2}}', 'a...j'),
        ('{{prompt:middletruncate:3}}', 'ab...j'),
        ('{{prompt:middletruncate:100}}', 'abcdefghij'),
    ],
)
def test_prompt_slices(task, template, expected):
    prompt = 'abcdefghij'
    assert task.replace_prompt_variable(template, prompt) == expected
    assert task.moa_response_generation_template(template, prompt, []) == expected


@pytest.mark.parametrize(
    'template, expected',
    [
        ('{{MESSAGES:END:0}}', ''),
        ('{{MESSAGES:END:1}}', 'USER: E'),
        ('{{MESSAGES:END:2}}', 'USER: D\nUSER: E'),
        ('{{MESSAGES:END:100}}', 'USER: A\nUSER: B\nUSER: C\nUSER: D\nUSER: E'),
        ('{{MESSAGES:MIDDLETRUNCATE:0}}', ''),
        ('{{MESSAGES:MIDDLETRUNCATE:1}}', 'USER: E'),
        ('{{MESSAGES:MIDDLETRUNCATE:2}}', 'USER: A\nUSER: E'),
        ('{{MESSAGES:MIDDLETRUNCATE:3}}', 'USER: A\nUSER: D\nUSER: E'),
        ('{{MESSAGES:MIDDLETRUNCATE:100}}', 'USER: A\nUSER: B\nUSER: C\nUSER: D\nUSER: E'),
    ],
)
def test_message_slices(task, template, expected):
    messages = [{'role': 'user', 'content': content} for content in 'ABCDE']
    assert task.replace_messages_variable(template, messages) == expected


@pytest.mark.parametrize('selector', ['end', 'middletruncate'])
def test_lengths_beyond_int_digit_limit(task, selector):
    length = '9' * 5000
    prompt_template = f'{{{{prompt:{selector}:{length}}}}}'
    messages_template = f'{{{{MESSAGES:{selector.upper()}:{length}}}}}'
    assert task.replace_prompt_variable(prompt_template, 'abc') == 'abc'
    assert task.moa_response_generation_template(prompt_template, 'abc', []) == 'abc'
    assert task.replace_messages_variable(messages_template, [{'role': 'user', 'content': 'abc'}]) == 'USER: abc'
