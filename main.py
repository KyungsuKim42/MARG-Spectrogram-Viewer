"""
Spectrogram Viewer - 메인 진입점

macOS용 실시간 오디오 스펙트로그램 뷰어 및 비디오 익스포터 애플리케이션
"""

import sys
import traceback
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt

from ui_mainwindow import MainWindow


def exception_hook(exctype, value, tb):
    """전역 예외 핸들러"""
    error_msg = ''.join(traceback.format_exception(exctype, value, tb))
    print(error_msg)
    
    # 사용자에게 에러 표시
    QMessageBox.critical(
        None,
        "오류 발생",
        f"예상치 못한 오류가 발생했습니다:\n\n{error_msg}"
    )
    
    sys.exit(1)


def main():
    """애플리케이션 진입점"""
    # 전역 예외 핸들러 설정
    sys.excepthook = exception_hook
    
    # Qt Application 생성
    app = QApplication(sys.argv)
    
    # 애플리케이션 정보 설정
    app.setApplicationName("Spectrogram Viewer")
    app.setOrganizationName("SpectrogramViewer")
    app.setApplicationVersion("1.0.0")
    
    # High DPI 지원 (deprecated 경고 무시)
    # app.setAttribute(Qt.AA_UseHighDpiPixmaps)  # Qt6에서는 기본으로 활성화됨
    
    # 스타일 설정 (다크 모드 지원)
    app.setStyle("Fusion")
    
    # 메인 윈도우 생성 및 표시
    try:
        window = MainWindow()
        window.show()
    except Exception as e:
        QMessageBox.critical(
            None,
            "초기화 오류",
            f"애플리케이션을 시작할 수 없습니다:\n\n{str(e)}\n\n"
            f"다음 사항을 확인하세요:\n"
            f"1. 모든 의존성이 설치되어 있는지 확인 (pip install -r requirements.txt)\n"
            f"2. Python 버전이 3.9 이상인지 확인\n"
            f"3. FFmpeg가 설치되어 있는지 확인 (brew install ffmpeg)"
        )
        sys.exit(1)
    
    # 이벤트 루프 실행
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

