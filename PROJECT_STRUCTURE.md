# 프로젝트 구조

```
a2s/
├── main.py                      # 앱 진입점
├── audio_player.py              # 오디오 로드 및 재생 제어
├── spectrogram_view.py          # 스펙트로그램 계산 및 시각화
├── ui_mainwindow.py             # 메인 윈도우 및 UI 구성
├── video_export.py              # 비디오 렌더링 및 인코딩
├── requirements.txt             # Python 의존성
├── SpectrogramViewer.spec       # PyInstaller 빌드 설정
├── test_generate_audio.py       # 테스트 오디오 생성 스크립트
├── README.md                    # 프로젝트 개요
├── QUICKSTART.md                # 빠른 시작 가이드
├── USAGE.md                     # 상세 사용 가이드
├── PROJECT_STRUCTURE.md         # 이 파일
└── .gitignore                   # Git 제외 파일
```

## 모듈 설명

### main.py
- 애플리케이션 진입점
- QApplication 생성 및 실행
- 전역 예외 처리

### audio_player.py
**클래스: `AudioPlayer(QObject)`**

오디오 파일 로드, 재생, 일시정지, 정지 기능을 제공합니다.

**주요 메서드:**
- `load_audio(filepath)`: 오디오 파일 로드
- `play()`: 재생/일시정지 해제
- `pause()`: 일시정지
- `stop()`: 정지
- `seek(time_sec)`: 특정 시간으로 이동
- `get_current_time()`: 현재 재생 시간 반환

**시그널:**
- `position_changed(float)`: 재생 위치 변경
- `playback_finished()`: 재생 완료
- `audio_loaded(str, float)`: 오디오 로드 완료

### spectrogram_view.py
**클래스: `SpectrogramView(QObject)`**

다양한 스펙트로그램을 계산하고 실시간으로 시각화합니다.

**지원 스펙트로그램 타입:**
- STFT Magnitude (선형)
- Mel-Spectrogram
- CQT (Constant-Q Transform)

**주요 메서드:**
- `set_audio_data(y, sr)`: 오디오 데이터 설정
- `set_spectrogram_type(spec_type, params)`: 타입 및 파라미터 설정
- `set_window_length(window_length_sec)`: 표시 윈도우 길이 설정
- `update_view(current_time)`: 재생 시간에 맞춰 뷰 업데이트
- `get_frame_at_time(time, width, height)`: 특정 시간의 프레임 반환

### ui_mainwindow.py
**클래스: `MainWindow(QMainWindow)`**

메인 UI를 구성하고 사용자 상호작용을 처리합니다.

**UI 구성:**
- 중앙: 스펙트로그램 뷰 (pyqtgraph PlotWidget)
- 우측: 설정 패널 (스크롤 가능)
  - 스펙트로그램 설정
  - 비디오 내보내기 설정
- 하단: 재생 컨트롤
  - 재생/일시정지/정지 버튼
  - 타임라인 슬라이더
  - 시간 표시

**주요 기능:**
- 드래그 앤 드롭으로 오디오 파일 로드
- 실시간 스펙트로그램 업데이트 (60fps)
- 파라미터 동적 변경
- 비디오 내보내기 진행 상황 표시

### video_export.py
**클래스:**
- `VideoExporter(QObject)`: 비디오 내보내기 관리
- `VideoExportThread(QThread)`: 백그라운드 렌더링 스레드

**기능:**
- 오프라인 렌더링 (프레임별 생성)
- FFmpeg를 통한 인코딩
- H.264 (mp4) 및 ProRes (mov) 지원
- 진행률 추적 및 취소 기능

**프로세스:**
1. 각 프레임의 스펙트로그램 이미지 생성
2. 임시 디렉토리에 PNG 저장
3. FFmpeg로 프레임 시퀀스 + 오디오 인코딩
4. 임시 파일 정리

## 데이터 흐름

```
[오디오 파일]
    ↓ (드래그 앤 드롭)
[MainWindow]
    ↓ (load_audio)
[AudioPlayer] ← librosa로 로드
    ↓ (오디오 데이터)
[SpectrogramView] ← librosa로 스펙트로그램 계산
    ↓ (실시간 업데이트)
[pyqtgraph ImageItem] ← 60fps로 렌더링
    ↓ (비디오 내보내기)
[VideoExporter] ← 프레임별 이미지 생성
    ↓ (FFmpeg 인코딩)
[비디오 파일 (mp4/mov)]
```

## 의존성 라이브러리

### GUI 및 시각화
- **PySide6**: Qt6 Python 바인딩
- **pyqtgraph**: 고속 2D 그래픽

### 오디오 처리
- **librosa**: 오디오 분석 및 스펙트로그램 계산
- **soundfile**: 오디오 파일 I/O
- **sounddevice**: 오디오 재생

### 수치 계산
- **numpy**: 배열 연산
- **scipy**: 과학 계산 (이미지 리사이징 등)

### 비디오 처리
- **ffmpeg-python**: FFmpeg Python 래퍼
- **Pillow**: 이미지 처리

## 설계 패턴

### Signal/Slot 패턴 (Qt)
- 컴포넌트 간 느슨한 결합
- 비동기 이벤트 처리

### Observer 패턴
- AudioPlayer가 재생 위치 변경 이벤트 발생
- MainWindow와 SpectrogramView가 구독

### Thread 패턴
- 비디오 렌더링을 백그라운드 스레드에서 실행
- UI 블로킹 방지

## 성능 최적화

1. **스펙트로그램 사전 계산**
   - 오디오 로드 시 전체 스펙트로그램 계산
   - 재생 중에는 슬라이싱만 수행

2. **pyqtgraph 사용**
   - OpenGL 기반 고속 렌더링
   - matplotlib보다 훨씬 빠름

3. **타이머 최적화**
   - 60fps (16ms) 업데이트
   - 재생 중에만 활성화

4. **비디오 렌더링 최적화**
   - 프레임을 임시 파일로 저장
   - FFmpeg가 최적화된 인코딩 수행

## 확장 가능성

### 쉽게 추가할 수 있는 기능:
- 색맵 선택 (viridis, plasma, magma 등)
- 로그 스케일 축
- 키보드 단축키
- 재생 속도 조절
- 루프 재생
- 오디오 효과 (이퀄라이저 등)
- 실시간 마이크 입력
- 여러 오디오 파일 동시 비교

### 구조적 이점:
- 모듈화된 설계로 컴포넌트 독립적 수정 가능
- Signal/Slot으로 새로운 기능 쉽게 연결
- 각 모듈이 명확한 책임을 가짐

## 테스트

### 수동 테스트
1. `python test_generate_audio.py`로 테스트 오디오 생성
2. 앱에서 생성된 파일 드래그 앤 드롭
3. 각 스펙트로그램 타입 테스트
4. 비디오 내보내기 테스트

### 향후 자동 테스트 추가 가능:
- unittest로 각 모듈 단위 테스트
- 스펙트로그램 계산 정확도 검증
- UI 자동화 테스트 (pytest-qt)

## 라이선스 및 배포

현재 프로젝트는 교육 목적으로 작성되었습니다.
상용 배포 시 다음 사항을 고려하세요:

1. **PySide6 라이선스**: LGPL
2. **librosa**: ISC License
3. **FFmpeg**: LGPL/GPL (코덱에 따라 다름)

배포 시 각 라이브러리의 라이선스를 확인하고 준수하세요.

