# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 빌드 스펙 — 윈도우 단일 실행 파일(onefile).

빌드:  pyinstaller --noconfirm --clean cn-screener.spec
결과:  dist\\중국주식스크리닝.exe
"""

block_cipher = None

a = Analysis(
    ['app_entry.py'],
    pathex=['.'],
    binaries=[],
    datas=[('config.json', '.'), ('cn_screener/data/hanja_ko.json.gz', 'cn_screener/data')],
    hiddenimports=[
        'cn_screener', 'cn_screener.cli', 'cn_screener.names_ko', 'cn_screener.report_html',
        'cn_screener.report_xlsx', 'cn_screener.report_pdf', 'cn_screener.ui',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'pandas', 'PIL', 'scipy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='중국주식스크리닝',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
