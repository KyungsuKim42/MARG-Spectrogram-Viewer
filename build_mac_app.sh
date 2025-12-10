#!/bin/bash
# MARG Spectrogram Viewer 맥용 앱 빌드 스크립트

echo "🚀 MARG Spectrogram Viewer 맥용 앱 빌드 시작..."
echo ""

# 1. .icns 파일 생성 (macOS 아이콘 형식)
echo "📦 1단계: .icns 아이콘 파일 생성..."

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

echo "✅ icon.icns 생성 완료!"
echo ""

# 2. PyInstaller로 앱 번들 생성
echo "📦 2단계: PyInstaller로 앱 번들 생성..."

pyinstaller --clean \
    --name="MARG Spectrogram Viewer" \
    --icon=icon.icns \
    --windowed \
    --noconfirm \
    --osx-bundle-identifier=com.marg.spectrogramviewer \
    --add-data="icon.png:." \
    main.py

echo "✅ 앱 번들 생성 완료!"
echo ""

# 3. 정리
echo "🧹 3단계: 임시 파일 정리..."
rm -rf icon.iconset
rm -rf build

echo "✅ 정리 완료!"
echo ""

echo "🎉 빌드 완료!"
echo ""
echo "📱 생성된 앱 위치:"
echo "   dist/MARG Spectrogram Viewer.app"
echo ""
echo "🚀 실행 방법:"
echo "   1. Finder에서 dist/ 폴더 열기"
echo "   2. 'MARG Spectrogram Viewer.app'을 Applications 폴더로 드래그"
echo "   3. 또는 더블클릭으로 바로 실행"
echo ""
echo "⚠️  처음 실행 시 보안 경고가 나올 수 있습니다:"
echo "   시스템 환경설정 > 보안 및 개인정보 보호 > 일반 > '확인 없이 열기' 클릭"
echo ""

