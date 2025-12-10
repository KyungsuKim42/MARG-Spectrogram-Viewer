# MARG Spectrogram Viewer - 맥용 앱 빌드 가이드

## 🎨 1. 아이콘 생성

```bash
# conda 환경 활성화
conda activate A2S

# 아이콘 생성 (icon.png와 다양한 크기의 icon_*x*.png 생성)
python create_icon.py
```

생성된 파일:
- `icon.png` (1024x1024)
- `icon_16x16.png`, `icon_32x32.png`, ..., `icon_1024x1024.png`

## 📦 2. 맥용 앱 빌드

### 2-1. 자동 빌드 (권장)

```bash
# 실행 권한 부여
chmod +x build_mac_app.sh

# 빌드 실행
./build_mac_app.sh
```

### 2-2. 수동 빌드

#### Step 1: .icns 파일 생성

```bash
# iconset 폴더 생성
mkdir -p icon.iconset

# 필요한 크기로 복사
cp icon_16x16.png icon.iconset/icon_16x16.png
cp icon_32x32.png icon.iconset/icon_16x16@2x.png
cp icon_32x32.png icon.iconset/icon_32x32.png
cp icon_64x64.png icon.iconset/icon_32x32@2x.png
cp icon_128x128.png icon.iconset/icon_128x128.png
cp icon_256x256.png icon.iconset/icon_128x128@2x.png
cp icon_256x256.png icon.iconset/icon_256x256.png
cp icon_512x512.png icon.iconset/icon_256x256@2x.png
cp icon_512x512.png icon.iconset/icon_512x512.png
cp icon_1024x1024.png icon.iconset/icon_512x512@2x.png

# .icns 파일 생성
iconutil -c icns icon.iconset -o icon.icns
```

#### Step 2: PyInstaller로 앱 번들 생성

```bash
pyinstaller --clean \
    --name="MARG Spectrogram Viewer" \
    --icon=icon.icns \
    --windowed \
    --noconfirm \
    --osx-bundle-identifier=com.marg.spectrogramviewer \
    --add-data="icon.png:." \
    main.py
```

#### Step 3: 정리

```bash
rm -rf icon.iconset
rm -rf build
```

## 🚀 3. 앱 실행

### 생성된 앱 위치
```
dist/MARG Spectrogram Viewer.app
```

### 실행 방법

**방법 1: Applications 폴더에 설치**
1. Finder에서 `dist/` 폴더 열기
2. `MARG Spectrogram Viewer.app`을 `/Applications` 폴더로 드래그
3. Launchpad에서 실행

**방법 2: 바로 실행**
```bash
open "dist/MARG Spectrogram Viewer.app"
```

## ⚠️ 4. 보안 경고 해결

처음 실행 시 macOS에서 "확인되지 않은 개발자" 경고가 나올 수 있습니다.

### 해결 방법:

1. **시스템 환경설정** 열기
2. **보안 및 개인 정보 보호** > **일반** 탭
3. 하단에 "확인 없이 열기" 버튼 클릭

또는:

```bash
# Gatekeeper 검사 제거 (자신의 앱이므로 안전함)
xattr -cr "dist/MARG Spectrogram Viewer.app"
```

## 🎁 5. 배포 (선택사항)

### DMG 파일 생성

앱을 배포하려면 DMG (디스크 이미지) 파일을 만드는 것이 일반적입니다.

```bash
# create-dmg 설치 (Homebrew 필요)
brew install create-dmg

# DMG 생성
create-dmg \
  --volname "MARG Spectrogram Viewer" \
  --volicon "icon.icns" \
  --window-pos 200 120 \
  --window-size 600 400 \
  --icon-size 100 \
  --icon "MARG Spectrogram Viewer.app" 175 120 \
  --hide-extension "MARG Spectrogram Viewer.app" \
  --app-drop-link 425 120 \
  "MARG-Spectrogram-Viewer.dmg" \
  "dist/"
```

### 코드 서명 (선택사항)

Apple Developer 계정이 있다면 코드 서명을 할 수 있습니다:

```bash
# 개발자 인증서 확인
security find-identity -v -p codesigning

# 서명
codesign --deep --force --verify --verbose \
  --sign "Developer ID Application: Your Name" \
  "dist/MARG Spectrogram Viewer.app"

# 공증 (notarization)
xcrun altool --notarize-app \
  --primary-bundle-id "com.marg.spectrogramviewer" \
  --username "your-apple-id@email.com" \
  --password "@keychain:AC_PASSWORD" \
  --file "MARG-Spectrogram-Viewer.dmg"
```

## 🔧 6. 문제 해결

### PyInstaller 오류

```bash
# PyInstaller 재설치
pip install --upgrade pyinstaller

# 캐시 삭제
rm -rf build dist *.spec
```

### 앱이 실행되지 않을 때

```bash
# 로그 확인
open "dist/MARG Spectrogram Viewer.app" 2>&1 | tee app_log.txt

# 또는 터미널에서 직접 실행
"dist/MARG Spectrogram Viewer.app/Contents/MacOS/MARG Spectrogram Viewer"
```

### 의존성 문제

```bash
# 필요한 모든 패키지 재설치
pip install -r requirements.txt
```

## 📋 7. 빌드 정보

- **앱 이름**: MARG Spectrogram Viewer
- **번들 ID**: com.marg.spectrogramviewer
- **아이콘**: MSV 로고 (Magma 컬러맵 배경)
- **지원 OS**: macOS 10.13 이상 권장
- **빌드 도구**: PyInstaller

## 🎉 완료!

이제 `dist/MARG Spectrogram Viewer.app`을 사용할 수 있습니다!

