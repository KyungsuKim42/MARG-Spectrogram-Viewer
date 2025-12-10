# 빠른 시작 가이드 - Spectrogram Viewer

## 1분 안에 시작하기

### 1단계: 설치

```bash
# 프로젝트 디렉토리로 이동
cd /Users/kyungsu/git/a2s

# 가상환경 생성
python3 -m venv venv

# 가상환경 활성화
source venv/bin/activate

# 의존성 설치
pip install -r requirements.txt

# FFmpeg 설치 (비디오 내보내기에 필요)
brew install ffmpeg
```

### 2단계: 실행

```bash
python main.py
```

### 3단계: 테스트 오디오 생성 (선택사항)

```bash
# 테스트용 오디오 파일 생성
python test_generate_audio.py

# 생성된 파일:
# - test_audio.wav: 여러 주파수의 순차 재생
# - test_chirp.wav: 주파수가 변하는 처프 신호
# - test_scale.wav: C 메이저 음계
```

### 4단계: 사용하기

1. **오디오 로드**: Finder에서 오디오 파일을 앱 창으로 드래그 앤 드롭
2. **재생**: 재생 버튼 클릭 (▶)
3. **스펙트로그램 확인**: 오른쪽에서 왼쪽으로 흐르는 시각화 확인
4. **설정 조정**: 우측 패널에서 파라미터 변경 후 "적용" 클릭
5. **비디오 내보내기**: 설정 후 "비디오 내보내기..." 버튼 클릭

## 빌드 (macOS .app 생성)

### 기본 빌드

```bash
pyinstaller SpectrogramViewer.spec
```

생성 위치: `dist/SpectrogramViewer.app`

### 설치

```bash
# Applications 폴더로 복사
cp -r dist/SpectrogramViewer.app /Applications/
```

## 트러블슈팅

### sounddevice 오류

```bash
brew reinstall portaudio
pip install --force-reinstall sounddevice
```

### FFmpeg 오류

```bash
brew install ffmpeg
# 또는
brew reinstall ffmpeg
```

### 의존성 문제

```bash
pip install --force-reinstall -r requirements.txt
```

## 다음 단계

자세한 사용법은 다음 문서를 참고하세요:
- [README.md](README.md): 전체 프로젝트 개요
- [USAGE.md](USAGE.md): 상세 사용 가이드

---

**이제 즐기세요!** 🎵📊🎬

