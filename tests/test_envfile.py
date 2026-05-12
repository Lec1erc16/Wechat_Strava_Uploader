from pathlib import Path

from src.app.envfile import read_env, update_env


def test_update_env_and_read(tmp_path: Path) -> None:
    env_path = tmp_path / '.env'
    env_path.write_text('A=1\n', encoding='utf-8')
    update_env(str(env_path), {'A': '2', 'B': 'x'})
    data = read_env(str(env_path))
    assert data['A'] == '2'
    assert data['B'] == 'x'
