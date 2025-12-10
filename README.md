# MARG Spectrogram Viewer

**MARG Spectrogram Viewer**는 실시간 오디오 스펙트로그램 시각화 및 비디오 내보내기 기능을 제공하는 macOS 데스크톱 애플리케이션입니다.

![MARG Spectrogram Viewer Icon](icon.png)

## ✨ 주요 기능

- 🎵 **드래그 앤 드롭**: Finder에서 오디오 파일을 끌어다 놓기
- 🎨 **실시간 스펙트로그램**: 오른쪽에서 왼쪽으로 흐르는 스크롤 애니메이션
- 🔧 **다양한 스펙트로그램 타입**:
  - STFT Magnitude (Linear)
  - Mel-Spectrogram
  - CQT (Constant-Q Transform)
- ⚙️ **파라미터 커스터마이징**: n_fft, hop_length, n_mels, window 타입 등
- 🎨 **컬러맵 선택**: Magma (기본값), Viridis
- 📺 **초기 표시 모드**: 오른쪽부터 시작 또는 앞에서부터 표시
- 🎬 **비디오 내보내기**: 
  - MP4/MOV 포맷 지원
  - 축 포함/미포함 옵션
  - FPS, 해상도, 품질 설정
  - 검은 배경 + 흰색 축 레이블
- 🎛️ **재생 컨트롤**: 재생/일시정지/정지, 타임라인 슬라이더

## 요구사항

- **운영체제**: macOS 10.15 (Catalina) 이상
- **Python**: 3.9 이상
- **FFmpeg**: 비디오 내보내기 기능을 위해 필요

### FFmpeg 설치

```bash
# Homebrew를 통한 설치
brew install ffmpeg
```

## 설치 방법

### 1. 저장소 클론

```bash
git clone <repository-url>
cd a2s
```

### 2. 가상환경 생성 (권장)

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. 의존성 설치

```bash
pip install -r requirements.txt
```

## 실행 방법

### 개발 환경에서 실행

```bash
python main.py
```

## 사용 방법

1. **오디오 파일 로드**:
   - Finder에서 `.wav`, `.mp3`, `.flac` 파일을 앱 창으로 드래그 앤 드롭

2. **스펙트로그램 설정**:
   - 우측 패널에서 스펙트로그램 타입 선택
   - 파라미터 조정 (n_fft, hop_length 등)
   - "적용" 버튼 클릭

3. **재생**:
   - 하단 재생 버튼 클릭
   - 스펙트로그램이 실시간으로 스크롤되며 시각화

4. **비디오 내보내기**:
   - 우측 패널 하단의 "비디오 내보내기" 섹션에서 설정
   - 출력 포맷, FPS, 해상도, 품질 선택
   - "비디오 내보내기..." 버튼 클릭

## macOS .app 번들 빌드

### 🎨 1단계: 아이콘 생성

MSV 로고 아이콘을 생성합니다:

```bash
python create_icon.py
```

### 📦 2단계: 앱 빌드

#### 자동 빌드 (권장)

```bash
./build_mac_app.sh
```

이 스크립트는 다음을 수행합니다:
1. `.icns` 파일 생성
2. PyInstaller로 앱 번들 생성
3. 임시 파일 정리

#### 수동 빌드

자세한 내용은 [BUILD_MAC_APP.md](BUILD_MAC_APP.md)를 참조하세요.

```bash
# .icns 파일 생성
iconutil -c icns icon.iconset -o icon.icns

# 앱 번들 생성
pyinstaller --clean \
  --name="MARG Spectrogram Viewer" \
  --icon=icon.icns \
  --windowed \
  --noconfirm \
  --osx-bundle-identifier=com.marg.spectrogramviewer \
  main.py
```

### .spec 파일을 사용한 고급 빌드

프로젝트에 포함된 `SpectrogramViewer.spec` 파일을 수정하여 사용:

```bash
pyinstaller SpectrogramViewer.spec
```

#### .spec 파일 커스터마이징 예시

```python
# SpectrogramViewer.spec
a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('icon.icns', '.')],  # 아이콘 파일 포함
    hiddenimports=[
        'librosa.core',
        'librosa.feature',
        'sounddevice',
        'scipy.signal',
        'sklearn.utils._cython_blas'  # librosa 의존성
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SpectrogramViewer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.icns',
)

app = BUNDLE(
    exe,
    name='SpectrogramViewer.app',
    icon='icon.icns',
    bundle_identifier='com.yourcompany.spectrogramviewer',
    info_plist={
        'NSHighResolutionCapable': 'True',
        'NSMicrophoneUsageDescription': 'This app needs microphone access for audio playback',
    },
)
```

### FFmpeg 번들링

FFmpeg 바이너리를 .app에 포함하려면:

1. FFmpeg 바이너리 다운로드:
```bash
brew install ffmpeg
cp /opt/homebrew/bin/ffmpeg ./
```

2. .spec 파일의 `binaries`에 추가:
```python
binaries=[('ffmpeg', '.')],
```

### 🚀 3단계: 앱 실행

빌드가 완료되면:

```bash
# 생성된 앱 위치
dist/MARG Spectrogram Viewer.app

# 바로 실행
open "dist/MARG Spectrogram Viewer.app"

# 또는 Applications 폴더로 이동
cp -r "dist/MARG Spectrogram Viewer.app" /Applications/
```

**⚠️ 보안 경고 해결:**

처음 실행 시 "확인되지 않은 개발자" 경고가 나타날 수 있습니다:

```bash
# Gatekeeper 검사 제거
xattr -cr "dist/MARG Spectrogram Viewer.app"
```

또는 **시스템 환경설정** > **보안 및 개인 정보 보호** > **일반**에서 "확인 없이 열기" 클릭

## 프로젝트 구조

```
a2s/
├── main.py                  # 앱 진입점
├── audio_player.py          # 오디오 로드 및 재생 제어
├── spectrogram_view.py      # 스펙트로그램 계산 및 시각화
├── ui_mainwindow.py         # 메인 윈도우 및 UI 구성
├── video_export.py          # 비디오 렌더링 및 인코딩
├── create_icon.py           # 앱 아이콘 생성 스크립트
├── build_mac_app.sh         # 맥용 앱 빌드 스크립트
├── icon.png                 # 앱 아이콘 (1024x1024)
├── icon_*x*.png             # 다양한 크기의 아이콘
├── requirements.txt         # Python 의존성
├── README.md                # 이 문서
├── BUILD_MAC_APP.md         # 맥용 앱 빌드 상세 가이드
├── USAGE.md                 # 상세 사용 가이드
└── PROJECT_STRUCTURE.md     # 프로젝트 구조 문서
```

## 지원 오디오 포맷

- WAV (.wav)
- MP3 (.mp3)
- FLAC (.flac)
- OGG (.ogg)
- M4A (.m4a)

## 문제 해결

### sounddevice 에러

```bash
# PortAudio 재설치
brew reinstall portaudio
pip install --force-reinstall sounddevice
```

### FFmpeg 관련 에러

```bash
# FFmpeg 설치 확인
which ffmpeg

# 없으면 설치
brew install ffmpeg
```

### librosa 임포트 에러

```bash
# numba 의존성 재설치
pip install --force-reinstall numba librosa
```

## 라이선스

MIT License

## 기여

이슈 및 풀 리퀘스트는 언제든 환영합니다!

