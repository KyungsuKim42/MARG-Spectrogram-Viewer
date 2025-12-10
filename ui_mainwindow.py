"""
메인 윈도우 및 UI 구성 모듈

이 모듈은 애플리케이션의 메인 윈도우를 구성하고,
드래그앤드롭, 컨트롤 패널, 비디오 내보내기 등의 UI 기능을 제공합니다.
"""

import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QLabel, QSlider, QComboBox, QSpinBox,
    QDoubleSpinBox, QGroupBox, QScrollArea, QFileDialog,
    QMessageBox, QProgressDialog, QSizePolicy, QCheckBox
)
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent

from audio_player import AudioPlayer
from spectrogram_view import SpectrogramView
from video_export import VideoExporter


class MainWindow(QMainWindow):
    """메인 윈도우 클래스"""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Spectrogram Viewer")
        self.setGeometry(100, 100, 1200, 700)
        
        # 드래그 앤 드롭 활성화
        self.setAcceptDrops(True)
        
        # 컴포넌트 초기화
        self.audio_player = AudioPlayer()
        self.spectrogram_view = SpectrogramView()
        self.video_exporter = VideoExporter()
        
        # 현재 로드된 오디오 파일 경로
        self.current_audio_path = None
        
        # UI 구성
        self._setup_ui()
        
        # 시그널 연결
        self._connect_signals()
        
        # 업데이트 타이머 (60fps)
        self.update_timer = QTimer()
        self.update_timer.setInterval(16)  # ~60fps
        self.update_timer.timeout.connect(self._update_spectrogram)
    
    def _setup_ui(self):
        """UI를 구성합니다."""
        # 중앙 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 메인 레이아웃
        main_layout = QHBoxLayout(central_widget)
        
        # 왼쪽: 스펙트로그램 뷰
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # 파일 정보 레이블
        self.file_info_label = QLabel("오디오 파일을 드래그 앤 드롭하세요")
        self.file_info_label.setAlignment(Qt.AlignCenter)
        self.file_info_label.setStyleSheet("padding: 10px; background-color: #2a2a2a; color: white;")
        left_layout.addWidget(self.file_info_label)
        
        # 스펙트로그램 뷰
        left_layout.addWidget(self.spectrogram_view.get_widget())
        
        # 하단 컨트롤
        controls_widget = self._create_playback_controls()
        left_layout.addWidget(controls_widget)
        
        # 우측: 설정 패널
        right_widget = self._create_settings_panel()
        
        # 레이아웃에 추가
        main_layout.addWidget(left_widget, stretch=3)
        main_layout.addWidget(right_widget, stretch=1)
    
    def _create_playback_controls(self) -> QWidget:
        """재생 컨트롤을 생성합니다."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 5, 10, 10)
        
        # 타임라인 슬라이더
        self.timeline_slider = QSlider(Qt.Horizontal)
        self.timeline_slider.setMinimum(0)
        self.timeline_slider.setMaximum(1000)
        self.timeline_slider.setValue(0)
        self.timeline_slider.sliderPressed.connect(self._on_slider_pressed)
        self.timeline_slider.sliderReleased.connect(self._on_slider_released)
        layout.addWidget(self.timeline_slider)
        
        # 버튼 및 시간 표시
        button_layout = QHBoxLayout()
        
        # 재생/일시정지 버튼
        self.play_button = QPushButton("▶ 재생")
        self.play_button.clicked.connect(self._on_play_clicked)
        self.play_button.setEnabled(False)
        button_layout.addWidget(self.play_button)
        
        # 정지 버튼
        self.stop_button = QPushButton("■ 정지")
        self.stop_button.clicked.connect(self._on_stop_clicked)
        self.stop_button.setEnabled(False)
        button_layout.addWidget(self.stop_button)
        
        button_layout.addStretch()
        
        # 시간 표시
        self.time_label = QLabel("0:00 / 0:00")
        button_layout.addWidget(self.time_label)
        
        layout.addLayout(button_layout)
        
        return widget
    
    def _create_settings_panel(self) -> QWidget:
        """설정 패널을 생성합니다."""
        # 스크롤 영역
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(300)
        
        # 패널 위젯
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 스펙트로그램 설정
        spec_group = self._create_spectrogram_settings()
        layout.addWidget(spec_group)
        
        # 비디오 내보내기 설정
        video_group = self._create_video_export_settings()
        layout.addWidget(video_group)
        
        layout.addStretch()
        
        scroll.setWidget(panel)
        return scroll
    
    def _create_spectrogram_settings(self) -> QGroupBox:
        """스펙트로그램 설정 그룹을 생성합니다."""
        group = QGroupBox("스펙트로그램 설정")
        layout = QVBoxLayout()
        
        # 타입 선택
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("타입:"))
        self.spec_type_combo = QComboBox()
        self.spec_type_combo.addItems([
            SpectrogramView.TYPE_STFT,
            SpectrogramView.TYPE_MEL,
            SpectrogramView.TYPE_CQT
        ])
        self.spec_type_combo.currentTextChanged.connect(self._on_spec_type_changed)
        type_layout.addWidget(self.spec_type_combo)
        layout.addLayout(type_layout)
        
        # 컬러맵 선택
        colormap_layout = QHBoxLayout()
        colormap_layout.addWidget(QLabel("컬러맵:"))
        self.colormap_combo = QComboBox()
        self.colormap_combo.addItems(['magma', 'viridis'])  # magma를 기본값으로
        self.colormap_combo.currentTextChanged.connect(self._on_colormap_changed)
        colormap_layout.addWidget(self.colormap_combo)
        layout.addLayout(colormap_layout)
        
        # 공통 파라미터
        layout.addWidget(QLabel("공통 파라미터:"))
        
        # n_fft
        nfft_layout = QHBoxLayout()
        nfft_layout.addWidget(QLabel("n_fft:"))
        self.nfft_spin = QSpinBox()
        self.nfft_spin.setRange(256, 8192)
        self.nfft_spin.setSingleStep(256)
        self.nfft_spin.setValue(2048)
        nfft_layout.addWidget(self.nfft_spin)
        layout.addLayout(nfft_layout)
        
        # hop_length
        hop_layout = QHBoxLayout()
        hop_layout.addWidget(QLabel("hop_length:"))
        self.hop_spin = QSpinBox()
        self.hop_spin.setRange(64, 2048)
        self.hop_spin.setSingleStep(64)
        self.hop_spin.setValue(512)
        hop_layout.addWidget(self.hop_spin)
        layout.addLayout(hop_layout)
        
        # window
        window_layout = QHBoxLayout()
        window_layout.addWidget(QLabel("window:"))
        self.window_combo = QComboBox()
        self.window_combo.addItems(['hann', 'hamming', 'blackman', 'bartlett'])
        window_layout.addWidget(self.window_combo)
        layout.addLayout(window_layout)
        
        # Mel 전용 파라미터
        self.mel_group = QGroupBox("Mel 파라미터")
        mel_layout = QVBoxLayout()
        
        # n_mels
        nmels_layout = QHBoxLayout()
        nmels_layout.addWidget(QLabel("n_mels:"))
        self.nmels_spin = QSpinBox()
        self.nmels_spin.setRange(32, 256)
        self.nmels_spin.setValue(128)
        nmels_layout.addWidget(self.nmels_spin)
        mel_layout.addLayout(nmels_layout)
        
        # fmin
        fmin_layout = QHBoxLayout()
        fmin_layout.addWidget(QLabel("fmin:"))
        self.fmin_spin = QSpinBox()
        self.fmin_spin.setRange(0, 1000)
        self.fmin_spin.setValue(0)
        fmin_layout.addWidget(self.fmin_spin)
        mel_layout.addLayout(fmin_layout)
        
        # fmax
        fmax_layout = QHBoxLayout()
        fmax_layout.addWidget(QLabel("fmax:"))
        self.fmax_spin = QSpinBox()
        self.fmax_spin.setRange(1000, 20000)
        self.fmax_spin.setValue(8000)
        fmax_layout.addWidget(self.fmax_spin)
        mel_layout.addLayout(fmax_layout)
        
        self.mel_group.setLayout(mel_layout)
        self.mel_group.setVisible(False)
        layout.addWidget(self.mel_group)
        
        # CQT 전용 파라미터
        self.cqt_group = QGroupBox("CQT 파라미터")
        cqt_layout = QVBoxLayout()
        
        # n_bins
        nbins_layout = QHBoxLayout()
        nbins_layout.addWidget(QLabel("n_bins:"))
        self.nbins_spin = QSpinBox()
        self.nbins_spin.setRange(12, 120)
        self.nbins_spin.setValue(84)
        nbins_layout.addWidget(self.nbins_spin)
        cqt_layout.addLayout(nbins_layout)
        
        # bins_per_octave
        bpo_layout = QHBoxLayout()
        bpo_layout.addWidget(QLabel("bins_per_octave:"))
        self.bpo_spin = QSpinBox()
        self.bpo_spin.setRange(12, 48)
        self.bpo_spin.setValue(12)
        bpo_layout.addWidget(self.bpo_spin)
        cqt_layout.addLayout(bpo_layout)
        
        self.cqt_group.setLayout(cqt_layout)
        self.cqt_group.setVisible(False)
        layout.addWidget(self.cqt_group)
        
        # 창 크기 설정
        window_length_layout = QHBoxLayout()
        window_length_layout.addWidget(QLabel("창 크기 (초):"))
        self.window_length_spin = QDoubleSpinBox()
        self.window_length_spin.setRange(1.0, 30.0)
        self.window_length_spin.setSingleStep(0.5)
        self.window_length_spin.setValue(5.0)
        window_length_layout.addWidget(self.window_length_spin)
        layout.addLayout(window_length_layout)
        
        # 초기 표시 모드
        self.start_mode_checkbox = QCheckBox("앞에서부터 표시")
        self.start_mode_checkbox.setChecked(False)  # 기본값: 오른쪽부터 시작
        self.start_mode_checkbox.stateChanged.connect(self._on_start_mode_changed)
        layout.addWidget(self.start_mode_checkbox)
        
        # 적용 버튼
        self.apply_button = QPushButton("적용")
        self.apply_button.clicked.connect(self._on_apply_settings)
        self.apply_button.setEnabled(False)
        layout.addWidget(self.apply_button)
        
        group.setLayout(layout)
        return group
    
    def _create_video_export_settings(self) -> QGroupBox:
        """비디오 내보내기 설정 그룹을 생성합니다."""
        group = QGroupBox("비디오 내보내기")
        layout = QVBoxLayout()
        
        # 출력 포맷
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("포맷:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(['mp4 (H.264)', 'mov (ProRes)'])
        format_layout.addWidget(self.format_combo)
        layout.addLayout(format_layout)
        
        # FPS
        fps_layout = QHBoxLayout()
        fps_layout.addWidget(QLabel("FPS:"))
        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(15, 60)
        self.fps_spin.setValue(30)
        fps_layout.addWidget(self.fps_spin)
        layout.addLayout(fps_layout)
        
        # 해상도
        layout.addWidget(QLabel("해상도:"))
        
        width_layout = QHBoxLayout()
        width_layout.addWidget(QLabel("가로:"))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(640, 1920)
        self.width_spin.setSingleStep(160)
        self.width_spin.setValue(1280)
        width_layout.addWidget(self.width_spin)
        layout.addLayout(width_layout)
        
        height_layout = QHBoxLayout()
        height_layout.addWidget(QLabel("세로:"))
        self.height_spin = QSpinBox()
        self.height_spin.setRange(480, 1080)
        self.height_spin.setSingleStep(120)
        self.height_spin.setValue(720)
        height_layout.addWidget(self.height_spin)
        layout.addLayout(height_layout)
        
        # 품질
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("품질:"))
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(['Low', 'Medium', 'High'])
        self.quality_combo.setCurrentIndex(1)  # Medium
        quality_layout.addWidget(self.quality_combo)
        layout.addLayout(quality_layout)
        
        # 축 포함 옵션
        self.include_axes_checkbox = QCheckBox("축 포함 (레이블, 틱)")
        self.include_axes_checkbox.setChecked(True)  # 기본값: 포함
        layout.addWidget(self.include_axes_checkbox)
        
        # 내보내기 버튼
        self.export_button = QPushButton("비디오 내보내기...")
        self.export_button.clicked.connect(self._on_export_video)
        self.export_button.setEnabled(False)
        layout.addWidget(self.export_button)
        
        group.setLayout(layout)
        return group
    
    def _connect_signals(self):
        """시그널과 슬롯을 연결합니다."""
        # 오디오 플레이어
        self.audio_player.audio_loaded.connect(self._on_audio_loaded)
        self.audio_player.position_changed.connect(self._on_position_changed)
        self.audio_player.playback_finished.connect(self._on_playback_finished)
        
        # 비디오 익스포터
        self.video_exporter.progress.connect(self._on_export_progress)
        self.video_exporter.finished.connect(self._on_export_finished)
        self.video_exporter.error.connect(self._on_export_error)
    
    def _on_spec_type_changed(self, spec_type: str):
        """스펙트로그램 타입이 변경되었을 때 호출됩니다."""
        # 타입별 파라미터 그룹 표시/숨김
        self.mel_group.setVisible(spec_type == SpectrogramView.TYPE_MEL)
        self.cqt_group.setVisible(spec_type == SpectrogramView.TYPE_CQT)
    
    def _on_colormap_changed(self, colormap: str):
        """컬러맵이 변경되었을 때 호출됩니다."""
        self.spectrogram_view.set_colormap(colormap)
    
    def _on_start_mode_changed(self, state):
        """초기 표시 모드가 변경되었을 때 호출됩니다."""
        self.spectrogram_view.set_start_mode(self.start_mode_checkbox.isChecked())
    
    def _on_apply_settings(self):
        """설정 적용 버튼을 클릭했을 때 호출됩니다."""
        # 파라미터 수집
        params = {
            'n_fft': self.nfft_spin.value(),
            'hop_length': self.hop_spin.value(),
            'window': self.window_combo.currentText(),
            'n_mels': self.nmels_spin.value(),
            'fmin': self.fmin_spin.value(),
            'fmax': self.fmax_spin.value(),
            'n_bins': self.nbins_spin.value(),
            'bins_per_octave': self.bpo_spin.value()
        }
        
        # 스펙트로그램 타입 및 파라미터 설정
        spec_type = self.spec_type_combo.currentText()
        self.spectrogram_view.set_spectrogram_type(spec_type, params)
        
        # 창 크기 설정
        window_length = self.window_length_spin.value()
        self.spectrogram_view.set_window_length(window_length)
        
        QMessageBox.information(self, "설정 적용", "설정이 적용되었습니다.")
    
    def _on_play_clicked(self):
        """재생 버튼을 클릭했을 때 호출됩니다."""
        if self.audio_player.is_playing:
            # 일시정지
            self.audio_player.pause()
            self.play_button.setText("▶ 재생")
            self.update_timer.stop()
        else:
            # 재생
            self.audio_player.play()
            self.play_button.setText("❚❚ 일시정지")
            self.update_timer.start()
    
    def _on_stop_clicked(self):
        """정지 버튼을 클릭했을 때 호출됩니다."""
        self.audio_player.stop()
        self.play_button.setText("▶ 재생")
        self.update_timer.stop()
        self.timeline_slider.setValue(0)
    
    def _on_slider_pressed(self):
        """슬라이더를 누를 때 호출됩니다."""
        self.update_timer.stop()
    
    def _on_slider_released(self):
        """슬라이더를 놓을 때 호출됩니다."""
        # 슬라이더 값에 따라 시간 계산
        duration = self.audio_player.get_duration()
        if duration > 0:
            time = (self.timeline_slider.value() / 1000.0) * duration
            self.audio_player.seek(time)
        
        if self.audio_player.is_playing:
            self.update_timer.start()
    
    def _on_audio_loaded(self, filename: str, duration: float):
        """오디오가 로드되었을 때 호출됩니다."""
        # 파일 정보 표시
        minutes = int(duration // 60)
        seconds = int(duration % 60)
        self.file_info_label.setText(f"{filename} ({minutes}:{seconds:02d})")
        
        # 버튼 활성화
        self.play_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.apply_button.setEnabled(True)
        self.export_button.setEnabled(True)
        
        # 스펙트로그램 뷰 업데이트
        self.spectrogram_view.set_audio_data(
            self.audio_player.audio_data,
            self.audio_player.sample_rate
        )
    
    def _on_position_changed(self, time: float):
        """재생 위치가 변경되었을 때 호출됩니다."""
        # 타임라인 슬라이더 업데이트
        duration = self.audio_player.get_duration()
        if duration > 0:
            value = int((time / duration) * 1000)
            self.timeline_slider.setValue(value)
        
        # 시간 표시 업데이트
        current_min = int(time // 60)
        current_sec = int(time % 60)
        total_min = int(duration // 60)
        total_sec = int(duration % 60)
        self.time_label.setText(
            f"{current_min}:{current_sec:02d} / {total_min}:{total_sec:02d}"
        )
    
    def _on_playback_finished(self):
        """재생이 끝났을 때 호출됩니다."""
        self.play_button.setText("▶ 재생")
        self.update_timer.stop()
    
    def _update_spectrogram(self):
        """스펙트로그램을 업데이트합니다."""
        current_time = self.audio_player.get_current_time()
        self.spectrogram_view.update_view(current_time)
    
    def _on_export_video(self):
        """비디오 내보내기 버튼을 클릭했을 때 호출됩니다."""
        if not self.current_audio_path:
            QMessageBox.warning(self, "오류", "오디오 파일이 로드되지 않았습니다.")
            return
        
        # 파일 저장 다이얼로그
        format_text = self.format_combo.currentText()
        if 'mp4' in format_text:
            ext = 'mp4'
            filter_str = "MP4 Files (*.mp4)"
        else:
            ext = 'mov'
            filter_str = "MOV Files (*.mov)"
        
        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "비디오 저장",
            f"spectrogram_output.{ext}",
            filter_str
        )
        
        if not output_path:
            return
        
        # 설정 수집
        fps = self.fps_spin.value()
        width = self.width_spin.value()
        height = self.height_spin.value()
        quality = self.quality_combo.currentText().lower()
        duration = self.audio_player.get_duration()
        include_axes = self.include_axes_checkbox.isChecked()
        
        # 프레임 생성 함수
        def get_frame(time):
            return self.spectrogram_view.get_frame_at_time(time, width, height, include_axes)
        
        # 진행 다이얼로그 생성
        self.progress_dialog = QProgressDialog(
            "비디오를 렌더링하는 중...",
            "취소",
            0, 100,
            self
        )
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setAutoClose(False)
        self.progress_dialog.canceled.connect(self.video_exporter.cancel)
        self.progress_dialog.show()
        
        # 비디오 내보내기 시작
        self.video_exporter.export(
            audio_path=self.current_audio_path,
            output_path=output_path,
            get_frame_func=get_frame,
            duration=duration,
            fps=fps,
            width=width,
            height=height,
            output_format=ext,
            quality=quality
        )
    
    def _on_export_progress(self, value: int):
        """비디오 내보내기 진행률이 업데이트될 때 호출됩니다."""
        if hasattr(self, 'progress_dialog'):
            self.progress_dialog.setValue(value)
    
    def _on_export_finished(self):
        """비디오 내보내기가 완료되었을 때 호출됩니다."""
        if hasattr(self, 'progress_dialog'):
            self.progress_dialog.close()
        
        QMessageBox.information(self, "완료", "비디오 내보내기가 완료되었습니다.")
    
    def _on_export_error(self, error_msg: str):
        """비디오 내보내기 중 오류가 발생했을 때 호출됩니다."""
        if hasattr(self, 'progress_dialog'):
            self.progress_dialog.close()
        
        QMessageBox.critical(self, "오류", f"비디오 내보내기 실패:\n\n{error_msg}")
    
    # 드래그 앤 드롭 구현
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """드래그 이벤트를 처리합니다."""
        if event.mimeData().hasUrls():
            # 첫 번째 파일 확인
            url = event.mimeData().urls()[0]
            filepath = url.toLocalFile()
            
            # 오디오 파일 확장자 확인
            ext = os.path.splitext(filepath)[1].lower()
            if ext in ['.wav', '.mp3', '.flac', '.ogg', '.m4a']:
                event.accept()  # acceptProposedAction 대신 accept 사용
    
    def dropEvent(self, event: QDropEvent):
        """드롭 이벤트를 처리합니다."""
        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            filepath = url.toLocalFile()
            
            # 드롭 수락
            event.accept()  # 파일이 돌아가는 애니메이션 방지
            
            # 오디오 파일 로드
            self._load_audio_file(filepath)
    
    def _load_audio_file(self, filepath: str):
        """오디오 파일을 로드합니다."""
        try:
            # 재생 중이면 정지
            if self.audio_player.is_playing:
                self.audio_player.stop()
            
            # 오디오 로드
            self.audio_player.load_audio(filepath)
            self.current_audio_path = filepath
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "오류",
                f"오디오 파일 로드 실패:\n\n{str(e)}"
            )

