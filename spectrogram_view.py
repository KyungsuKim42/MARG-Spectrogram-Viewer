"""
스펙트로그램 계산 및 시각화 모듈

이 모듈은 다양한 종류의 스펙트로그램을 계산하고,
pyqtgraph를 사용하여 실시간으로 시각화하는 기능을 제공합니다.
"""

import numpy as np
import librosa
import pyqtgraph as pg
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage
from typing import Dict, Optional, Tuple


class SpectrogramView(QObject):
    """
    스펙트로그램 생성 및 시각화를 담당하는 클래스
    
    Signals:
        spectrogram_updated: 스펙트로그램이 업데이트될 때 발생
    """
    
    spectrogram_updated = Signal()
    
    # 스펙트로그램 타입 상수
    TYPE_STFT = "STFT Magnitude"
    TYPE_MEL = "Mel-Spectrogram"
    TYPE_CQT = "CQT"
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # PlotWidget 생성
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('k')
        self.plot_widget.showGrid(x=False, y=False)
        
        # Y축 레이블 여백 설정 (숫자 잘림 방지)
        self.plot_widget.getAxis('left').setWidth(60)
        
        # 상하좌우 여백 설정 (위쪽 숫자 잘림 방지)
        self.plot_widget.getViewBox().setContentsMargins(0, 10, 0, 0)  # left, top, right, bottom
        
        # 마우스 인터랙션 비활성화 (줌/팬 등)
        self.plot_widget.setMouseEnabled(x=False, y=False)
        self.plot_widget.setMenuEnabled(False)
        
        # ImageItem 생성 (고속 렌더링)
        self.img_item = pg.ImageItem()
        self.plot_widget.addItem(self.img_item)
        
        # 색맵 설정 (기본값: magma)
        colors = [
            (0, 0, 4),
            (28, 16, 68),
            (79, 18, 123),
            (129, 37, 129),
            (181, 54, 122),
            (229, 80, 100),
            (251, 135, 97),
            (254, 194, 135),
            (252, 253, 191)
        ]
        cmap = pg.ColorMap(pos=np.linspace(0.0, 1.0, len(colors)), color=colors)
        self.img_item.setLookupTable(cmap.getLookupTable())
        
        # 축 레이블
        self.plot_widget.setLabel('left', 'Frequency (Hz)')
        self.plot_widget.setLabel('bottom', 'Time (Sec)')
        
        # 초기 Y축 범위 설정 (오디오 로드 전)
        self.plot_widget.setYRange(0, 22050, padding=0.02)
        self.plot_widget.setXRange(0, 5, padding=0)
        
        # 오디오 데이터
        self.audio_data = None
        self.sample_rate = None
        
        # 스펙트로그램 데이터
        self.spectrogram = None
        self.spec_times = None  # 시간 축
        self.spec_freqs = None  # 주파수 축
        
        # 스펙트로그램 설정
        self.spec_type = self.TYPE_STFT
        self.params = {
            'n_fft': 2048,
            'hop_length': 512,
            'window': 'hann',
            'n_mels': 128,
            'fmin': 0,
            'fmax': 8000,
            'n_bins': 84,
            'bins_per_octave': 12
        }
        
        # 슬라이딩 윈도우 설정
        self.window_length_sec = 5.0  # 화면에 보여줄 시간 길이 (초)
        self.current_time = 0.0
        
        # 컬러맵 설정
        self.colormap_name = 'magma'  # 기본값: magma
        
        # Y축 범위 (주파수)
        self.y_min = 0
        self.y_max = 22050  # 기본값, 샘플링 레이트에 따라 업데이트됨
        
        # 초기 표시 모드
        self.start_from_beginning = False  # False: 오른쪽부터 시작, True: 전체 표시
        
    def get_widget(self):
        """PlotWidget를 반환합니다."""
        return self.plot_widget
    
    def set_start_mode(self, start_from_beginning: bool):
        """
        초기 표시 모드를 설정합니다.
        
        Args:
            start_from_beginning: True면 전체 표시, False면 오른쪽부터 시작
        """
        self.start_from_beginning = start_from_beginning
    
    def set_colormap(self, colormap_name: str):
        """
        컬러맵을 설정합니다.
        
        Args:
            colormap_name: 컬러맵 이름 ('viridis' 또는 'magma')
        """
        self.colormap_name = colormap_name
        
        # 컬러맵 생성
        if colormap_name == 'magma':
            colors = [
                (0, 0, 4),        # 검은색에 가까운 보라
                (28, 16, 68),     # 진한 보라
                (79, 18, 123),    # 보라
                (129, 37, 129),   # 자주
                (181, 54, 122),   # 분홍
                (229, 80, 100),   # 주황-분홍
                (251, 135, 97),   # 주황
                (254, 194, 135),  # 노랑-주황
                (252, 253, 191)   # 연한 노랑
            ]
        else:  # viridis
            colors = [
                (68, 1, 84),      # 진한 보라
                (59, 82, 139),    # 파랑
                (33, 145, 140),   # 청록
                (94, 201, 98),    # 연두
                (253, 231, 37)    # 노랑
            ]
        
        cmap = pg.ColorMap(pos=np.linspace(0.0, 1.0, len(colors)), color=colors)
        self.img_item.setLookupTable(cmap.getLookupTable())
    
    def set_audio_data(self, audio_data: np.ndarray, sample_rate: int):
        """
        오디오 데이터를 설정하고 스펙트로그램을 계산합니다.
        
        Args:
            audio_data: 오디오 샘플 배열 (1D)
            sample_rate: 샘플링 레이트
        """
        self.audio_data = audio_data
        self.sample_rate = sample_rate
        
        # Y축 범위를 Nyquist 주파수로 설정
        self.y_max = sample_rate / 2  # Nyquist frequency
        
        # 스펙트로그램 계산
        self._compute_spectrogram()
        
        # 초기 뷰 업데이트
        self.update_view(0.0)
    
    def set_spectrogram_type(self, spec_type: str, params: Optional[Dict] = None):
        """
        스펙트로그램 타입과 파라미터를 설정합니다.
        
        Args:
            spec_type: 스펙트로그램 타입
            params: 스펙트로그램 파라미터 딕셔너리
        """
        self.spec_type = spec_type
        
        if params:
            self.params.update(params)
        
        # Y축 틱을 기본으로 리셋 (타입이 바뀔 때)
        axis = self.plot_widget.getAxis('left')
        axis.setTicks(None)
        
        # 오디오 데이터가 있으면 재계산
        if self.audio_data is not None:
            self._compute_spectrogram()
            self.update_view(self.current_time)
    
    def set_window_length(self, window_length_sec: float):
        """
        화면에 보여줄 시간 길이를 설정합니다.
        
        Args:
            window_length_sec: 윈도우 길이 (초)
        """
        self.window_length_sec = window_length_sec
        self.update_view(self.current_time)
    
    def update_view(self, current_time: float):
        """
        현재 재생 시간에 맞춰 스펙트로그램 뷰를 업데이트합니다.
        오른쪽에서 왼쪽으로 스크롤되는 슬라이딩 윈도우 방식.
        현재 시간이 항상 창의 오른쪽 끝에 위치합니다.
        
        Args:
            current_time: 현재 재생 시간 (초)
        """
        if self.spectrogram is None or self.spec_times is None:
            return
        
        self.current_time = current_time
        
        # 슬라이딩 윈도우 계산
        if self.start_from_beginning:
            # 처음부터 표시: [0, window_length] 범위를 유지하며 스크롤
            window_start = 0
            window_end = self.window_length_sec
            
            # 데이터 범위는 현재 시간까지
            data_start = 0
            data_end = min(current_time, self.spec_times[-1])
        else:
            # 오른쪽부터 시작: 현재 시간이 항상 오른쪽 끝
            window_start = current_time - self.window_length_sec
            window_end = current_time
            
            # 실제 데이터 범위 계산 (음수 시간은 없으므로 0 이상)
            data_start = max(0, window_start)
            data_end = min(current_time, self.spec_times[-1])
        
        # 시간 인덱스 찾기
        start_idx = np.searchsorted(self.spec_times, data_start)
        end_idx = np.searchsorted(self.spec_times, data_end)
        
        if end_idx <= start_idx:
            end_idx = start_idx + 1
        
        # 해당 구간의 스펙트로그램 추출
        spec_slice = self.spectrogram[:, start_idx:end_idx]
        
        # 이미지 업데이트 (transpose하여 올바른 방향으로 표시)
        if self.spectrogram is not None:
            vmin = self.spectrogram.min()
            vmax = self.spectrogram.max()
            self.img_item.setImage(spec_slice.T, levels=(vmin, vmax))
        else:
            self.img_item.setImage(spec_slice.T, autoLevels=True)
        
        # 축 범위 설정
        # setRect(x, y, width, height): 이미지가 그려질 실제 좌표 공간
        # 실제 데이터가 있는 시간 범위
        actual_start_time = self.spec_times[start_idx] if start_idx < len(self.spec_times) else data_start
        actual_end_time = self.spec_times[end_idx-1] if end_idx > 0 and end_idx <= len(self.spec_times) else data_end
        
        # Mel/CQT는 주파수 축이 비선형이므로 픽셀 좌표로 설정
        # STFT는 선형이므로 실제 주파수로 설정
        if self.spec_type in [self.TYPE_MEL, self.TYPE_CQT]:
            # 비선형 스케일: 픽셀 인덱스 (0 ~ n_bins)
            self.img_item.setRect(
                actual_start_time,  # x 시작 (시간)
                0,  # y 시작 (픽셀 인덱스)
                actual_end_time - actual_start_time,  # width (시간 범위)
                len(self.spec_freqs)  # height (픽셀 개수)
            )
            # Y축 범위를 픽셀로 설정 (padding으로 여유 공간 추가)
            self.plot_widget.setYRange(0, len(self.spec_freqs), padding=0.02)
            
            # Y축 틱을 실제 주파수로 설정
            self._update_frequency_ticks()
        else:
            # 선형 스케일 (STFT): 실제 주파수
            self.img_item.setRect(
                actual_start_time,  # x 시작 (시간)
                self.y_min,  # y 시작 (0 Hz)
                actual_end_time - actual_start_time,  # width (시간 범위)
                self.y_max - self.y_min  # height (Nyquist 주파수까지)
            )
            # Y축 범위를 Nyquist 주파수로 고정 (padding으로 여유 공간 추가)
            self.plot_widget.setYRange(self.y_min, self.y_max, padding=0.02)
        
        # 고정된 창 크기 유지 (현재 시간이 항상 오른쪽 끝)
        self.plot_widget.setXRange(window_start, window_end, padding=0)
        
        self.spectrogram_updated.emit()
    
    def _update_frequency_ticks(self):
        """
        Mel/CQT 스펙트로그램의 Y축 틱을 실제 주파수로 업데이트합니다.
        """
        if self.spec_freqs is None or len(self.spec_freqs) == 0:
            return
        
        # Y축 객체 가져오기
        axis = self.plot_widget.getAxis('left')
        
        # 틱 위치 및 레이블 생성
        # 적절한 간격으로 몇 개의 주파수만 표시
        n_ticks = min(8, len(self.spec_freqs))
        tick_indices = np.linspace(0, len(self.spec_freqs) - 1, n_ticks, dtype=int)
        
        ticks = []
        for idx in tick_indices:
            freq_hz = self.spec_freqs[idx]
            if freq_hz >= 1000:
                # 1kHz 이상은 kHz로 표시
                label = f"{freq_hz/1000:.1f}k"
            else:
                # 1kHz 미만은 Hz로 표시
                label = f"{int(freq_hz)}"
            ticks.append((idx, label))
        
        # 축에 틱 설정
        axis.setTicks([ticks])
    
    def get_frame_at_time(self, time: float, width: int = 800, height: int = 600, include_axes: bool = True) -> np.ndarray:
        """
        특정 시간의 스펙트로그램 프레임을 이미지로 반환합니다.
        (비디오 내보내기용)
        
        Args:
            time: 시간 (초)
            width: 이미지 가로 크기
            height: 이미지 세로 크기
            include_axes: 축(레이블, 틱 등)을 포함할지 여부
            
        Returns:
            np.ndarray: RGB 이미지 배열 (height, width, 3)
        """
        if self.spectrogram is None or self.spec_times is None:
            return np.zeros((height, width, 3), dtype=np.uint8)
        
        # 축 포함 모드: matplotlib을 사용하여 렌더링
        # (Qt 위젯을 스레드에서 조작하면 문제가 발생하므로)
        if include_axes:
            import matplotlib
            matplotlib.use('Agg')  # 백엔드를 non-GUI로 설정
            import matplotlib.pyplot as plt
            from matplotlib.colors import LinearSegmentedColormap
            
            # Figure 생성 (검은 배경)
            dpi = 100
            fig = plt.figure(figsize=(width/dpi, height/dpi), dpi=dpi, facecolor='black')
            ax = fig.add_subplot(111, facecolor='black')
            
            # 슬라이딩 윈도우 계산
            if self.start_from_beginning:
                window_start = 0
                window_end = self.window_length_sec
                data_start = 0
                data_end = min(time, self.spec_times[-1])
            else:
                window_start = time - self.window_length_sec
                window_end = time
                data_start = max(0, window_start)
                data_end = min(time, self.spec_times[-1])
            
            start_idx = np.searchsorted(self.spec_times, data_start)
            end_idx = np.searchsorted(self.spec_times, data_end)
            
            if end_idx <= start_idx:
                end_idx = start_idx + 1
            
            # 인덱스 범위 체크
            end_idx = min(end_idx, len(self.spec_times))
            
            spec_slice = self.spectrogram[:, start_idx:end_idx]
            
            # matplotlib 컬러맵 생성
            if self.colormap_name == 'magma':
                cmap_colors = self._get_magma_colormap() / 255.0
            else:
                cmap_colors = self._get_viridis_colormap() / 255.0
            cmap = LinearSegmentedColormap.from_list('custom', cmap_colors)
            
            # 스펙트로그램 표시 (extent 계산 시 최소 차이 보장)
            time_start = self.spec_times[start_idx]
            time_end = self.spec_times[min(end_idx-1, len(self.spec_times)-1)]
            
            # 시작과 끝이 같으면 약간의 차이를 추가
            if abs(time_end - time_start) < 0.001:
                time_end = time_start + 0.001
            
            extent = [
                time_start,
                time_end,
                0 if self.spec_type in [self.TYPE_MEL, self.TYPE_CQT] else self.spec_freqs[0],
                len(self.spec_freqs) if self.spec_type in [self.TYPE_MEL, self.TYPE_CQT] else self.spec_freqs[-1]
            ]
            
            ax.imshow(spec_slice, aspect='auto', origin='lower', cmap=cmap,
                     extent=extent, interpolation='bilinear')
            
            # 축 설정
            ax.set_xlim(window_start, window_end)
            
            if self.spec_type in [self.TYPE_MEL, self.TYPE_CQT]:
                ax.set_ylim(0, len(self.spec_freqs))
                # Y축 틱 설정
                n_ticks = min(8, len(self.spec_freqs))
                tick_indices = np.linspace(0, len(self.spec_freqs) - 1, n_ticks, dtype=int)
                tick_labels = []
                for idx in tick_indices:
                    freq_hz = self.spec_freqs[idx]
                    if freq_hz >= 1000:
                        tick_labels.append(f"{freq_hz/1000:.1f}k")
                    else:
                        tick_labels.append(f"{int(freq_hz)}")
                ax.set_yticks(tick_indices)
                ax.set_yticklabels(tick_labels)
            else:
                ax.set_ylim(self.y_min, self.y_max)
            
            ax.set_xlabel('Time (Sec)', color='white')
            ax.set_ylabel('Frequency (Hz)', color='white')
            
            # 축 틱 색상을 흰색으로 설정
            ax.tick_params(colors='white', which='both')
            for spine in ax.spines.values():
                spine.set_edgecolor('white')
            
            # Figure를 numpy 배열로 변환
            fig.tight_layout(pad=0.5)
            fig.canvas.draw()
            
            # RGBA 배열로 변환 (matplotlib 3.8+ 호환)
            buf = np.frombuffer(fig.canvas.buffer_rgba(), dtype=np.uint8)
            arr = buf.reshape(fig.canvas.get_width_height()[::-1] + (4,))
            arr = arr[:, :, :3]  # RGB만 추출 (알파 채널 제거)
            
            plt.close(fig)
            
            return arr
        
        # 슬라이딩 윈도우 계산 (현재 시간이 오른쪽 끝)
        window_start = time - self.window_length_sec
        window_end = time
        
        # 실제 데이터 범위
        data_start = max(0, window_start)
        data_end = min(time, self.spec_times[-1])
        
        start_idx = np.searchsorted(self.spec_times, data_start)
        end_idx = np.searchsorted(self.spec_times, data_end)
        
        if end_idx <= start_idx:
            end_idx = start_idx + 1
        
        # 스펙트로그램 슬라이스 (주파수, 시간)
        spec_slice = self.spectrogram[:, start_idx:end_idx]
        
        # 전체 창 크기에 맞춰 빈 배열 생성
        # 초기에는 왼쪽에 빈 공간, 오른쪽에만 데이터
        if len(self.spec_times) > 1:
            time_per_frame = self.spec_times[1] - self.spec_times[0]
            total_time_frames = int(self.window_length_sec / time_per_frame)
        else:
            total_time_frames = spec_slice.shape[1]
        
        # 최소 1프레임 이상
        total_time_frames = max(1, total_time_frames)
        
        full_spec = np.ones((spec_slice.shape[0], total_time_frames)) * self.spectrogram.min()
        
        # 데이터가 있는 부분 계산
        if window_start < 0:
            # 초기: 왼쪽에 빈 공간, 오른쪽에 데이터
            if len(self.spec_times) > 1:
                offset_frames = int(-window_start / time_per_frame)
            else:
                offset_frames = 0
            
            # 경계 체크
            offset_frames = max(0, min(offset_frames, total_time_frames - 1))
            available_frames = min(spec_slice.shape[1], total_time_frames - offset_frames)
            
            if available_frames > 0:
                end_pos = min(offset_frames + available_frames, total_time_frames)
                copy_frames = end_pos - offset_frames
                full_spec[:, offset_frames:end_pos] = spec_slice[:, :copy_frames]
        else:
            # 정상: 전체 창 크기만큼 데이터
            available_frames = min(spec_slice.shape[1], total_time_frames)
            if available_frames > 0:
                full_spec[:, :available_frames] = spec_slice[:, :available_frames]
        
        # 정규화 (0-255)
        spec_min = self.spectrogram.min()
        spec_max = self.spectrogram.max()
        
        if spec_max - spec_min > 0:
            spec_normalized = (full_spec - spec_min) / (spec_max - spec_min) * 255.0
        else:
            spec_normalized = np.zeros_like(full_spec)
        
        # 0-255 범위로 클리핑
        spec_normalized = np.clip(spec_normalized, 0, 255)
        
        # 크기 조정: (주파수, 시간) -> (height, width)
        from scipy.ndimage import zoom
        
        height_factor = height / full_spec.shape[0]  # 주파수 차원
        width_factor = width / full_spec.shape[1]    # 시간 차원
        spec_resized = zoom(spec_normalized, (height_factor, width_factor), order=1)
        
        # 다시 한번 클리핑 (zoom 후 범위 벗어날 수 있음)
        spec_resized = np.clip(spec_resized, 0, 255).astype(np.uint8)
        
        # 축 미포함 모드: 스펙트로그램 데이터만 렌더링
        # 컬러맵 적용
        if self.colormap_name == 'magma':
            cmap = self._get_magma_colormap()
        else:
            cmap = self._get_viridis_colormap()
        
        # 안전한 인덱싱 (0-255 범위 보장)
        spec_resized = np.clip(spec_resized, 0, 255)
        spec_colored = cmap[spec_resized]
        
        # 상하 반전 (주파수가 아래에서 위로 증가하도록)
        spec_colored = np.flipud(spec_colored)
        
        return spec_colored.astype(np.uint8)
    
    def _compute_spectrogram(self):
        """현재 설정에 따라 스펙트로그램을 계산합니다."""
        if self.audio_data is None:
            return
        
        n_fft = self.params['n_fft']
        hop_length = self.params['hop_length']
        window = self.params['window']
        
        try:
            if self.spec_type == self.TYPE_STFT:
                # STFT Magnitude
                D = librosa.stft(
                    self.audio_data, 
                    n_fft=n_fft, 
                    hop_length=hop_length,
                    window=window
                )
                self.spectrogram = librosa.amplitude_to_db(np.abs(D), ref=np.max)
                
                # 주파수 축: 0 Hz ~ Nyquist 주파수
                self.spec_freqs = librosa.fft_frequencies(sr=self.sample_rate, n_fft=n_fft)
                
                # Y축 범위 업데이트
                self.y_min = 0
                self.y_max = self.sample_rate / 2
                
            elif self.spec_type == self.TYPE_MEL:
                # Mel-Spectrogram
                n_mels = self.params['n_mels']
                fmin = self.params['fmin']
                # fmax를 Nyquist 주파수로 제한
                fmax = min(self.params['fmax'], self.sample_rate / 2)
                
                mel_spec = librosa.feature.melspectrogram(
                    y=self.audio_data,
                    sr=self.sample_rate,
                    n_fft=n_fft,
                    hop_length=hop_length,
                    window=window,
                    n_mels=n_mels,
                    fmin=fmin,
                    fmax=fmax
                )
                self.spectrogram = librosa.power_to_db(mel_spec, ref=np.max)
                self.spec_freqs = librosa.mel_frequencies(
                    n_mels=n_mels, 
                    fmin=fmin, 
                    fmax=fmax
                )
                
            elif self.spec_type == self.TYPE_CQT:
                # Constant-Q Transform
                n_bins = self.params['n_bins']
                bins_per_octave = self.params['bins_per_octave']
                
                C = librosa.cqt(
                    self.audio_data,
                    sr=self.sample_rate,
                    hop_length=hop_length,
                    n_bins=n_bins,
                    bins_per_octave=bins_per_octave
                )
                self.spectrogram = librosa.amplitude_to_db(np.abs(C), ref=np.max)
                self.spec_freqs = librosa.cqt_frequencies(
                    n_bins=n_bins,
                    fmin=librosa.note_to_hz('C1'),
                    bins_per_octave=bins_per_octave
                )
            
            # 시간 축 계산
            self.spec_times = librosa.frames_to_time(
                np.arange(self.spectrogram.shape[1]),
                sr=self.sample_rate,
                hop_length=hop_length
            )
            
        except Exception as e:
            print(f"스펙트로그램 계산 오류: {str(e)}")
            # 기본 스펙트로그램 생성
            self.spectrogram = np.zeros((128, 100))
            self.spec_times = np.linspace(0, 1, 100)
            self.spec_freqs = np.linspace(0, self.sample_rate / 2, 128)
    
    def _get_viridis_colormap(self) -> np.ndarray:
        """
        viridis 컬러맵을 256x3 배열로 반환합니다.
        
        Returns:
            np.ndarray: (256, 3) RGB 컬러맵
        """
        # viridis 색맵 정의 (256 단계)
        colors = np.array([
            [68, 1, 84],
            [68, 2, 86],
            [69, 4, 87],
            [69, 5, 89],
            [70, 7, 90],
            [70, 8, 92],
            [70, 10, 93],
            [70, 11, 94],
            [71, 13, 96],
            [71, 14, 97],
            [71, 16, 99],
            [71, 17, 100],
            [71, 19, 101],
            [72, 20, 103],
            [72, 22, 104],
            [72, 23, 105],
            [72, 24, 106],
            [72, 26, 108],
            [72, 27, 109],
            [72, 28, 110],
            [72, 29, 111],
            [72, 31, 112],
            [72, 32, 113],
            [72, 33, 115],
            [72, 35, 116],
            [72, 36, 117],
            [72, 37, 118],
            [72, 38, 119],
            [72, 40, 120],
            [72, 41, 121],
            [71, 42, 122],
            [71, 44, 122],
            [71, 45, 123],
            [71, 46, 124],
            [71, 47, 125],
            [70, 48, 126],
            [70, 50, 126],
            [70, 51, 127],
            [70, 52, 128],
            [69, 53, 129],
            [69, 55, 129],
            [69, 56, 130],
            [68, 57, 131],
            [68, 58, 131],
            [68, 59, 132],
            [67, 61, 132],
            [67, 62, 133],
            [66, 63, 133],
            [66, 64, 134],
            [66, 65, 134],
            [65, 66, 135],
            [65, 68, 135],
            [64, 69, 136],
            [64, 70, 136],
            [63, 71, 136],
            [63, 72, 137],
            [62, 73, 137],
            [62, 74, 137],
            [62, 76, 138],
            [61, 77, 138],
            [61, 78, 138],
            [60, 79, 138],
            [60, 80, 139],
            [59, 81, 139],
            [59, 82, 139],
            [58, 83, 139],
            [58, 84, 140],
            [57, 85, 140],
            [57, 86, 140],
            [56, 88, 140],
            [56, 89, 140],
            [55, 90, 140],
            [55, 91, 141],
            [54, 92, 141],
            [54, 93, 141],
            [53, 94, 141],
            [53, 95, 141],
            [52, 96, 141],
            [52, 97, 141],
            [51, 98, 141],
            [51, 99, 141],
            [50, 100, 142],
            [50, 101, 142],
            [49, 102, 142],
            [49, 103, 142],
            [49, 104, 142],
            [48, 105, 142],
            [48, 106, 142],
            [47, 107, 142],
            [47, 108, 142],
            [46, 109, 142],
            [46, 110, 142],
            [46, 111, 142],
            [45, 112, 142],
            [45, 113, 142],
            [44, 113, 142],
            [44, 114, 142],
            [44, 115, 142],
            [43, 116, 142],
            [43, 117, 142],
            [42, 118, 142],
            [42, 119, 142],
            [42, 120, 142],
            [41, 121, 142],
            [41, 122, 142],
            [41, 123, 142],
            [40, 124, 142],
            [40, 125, 142],
            [39, 126, 142],
            [39, 127, 142],
            [39, 128, 142],
            [38, 129, 142],
            [38, 130, 142],
            [38, 130, 142],
            [37, 131, 142],
            [37, 132, 142],
            [37, 133, 142],
            [36, 134, 142],
            [36, 135, 142],
            [35, 136, 142],
            [35, 137, 142],
            [35, 138, 141],
            [34, 139, 141],
            [34, 140, 141],
            [34, 141, 141],
            [33, 142, 141],
            [33, 143, 141],
            [33, 144, 141],
            [33, 145, 140],
            [32, 146, 140],
            [32, 146, 140],
            [32, 147, 140],
            [31, 148, 140],
            [31, 149, 139],
            [31, 150, 139],
            [31, 151, 139],
            [31, 152, 139],
            [31, 153, 138],
            [31, 154, 138],
            [30, 155, 138],
            [30, 156, 137],
            [30, 157, 137],
            [31, 158, 137],
            [31, 159, 136],
            [31, 160, 136],
            [31, 161, 136],
            [31, 161, 135],
            [31, 162, 135],
            [32, 163, 134],
            [32, 164, 134],
            [33, 165, 133],
            [33, 166, 133],
            [34, 167, 133],
            [34, 168, 132],
            [35, 169, 131],
            [36, 170, 131],
            [37, 171, 130],
            [37, 172, 130],
            [38, 173, 129],
            [39, 173, 129],
            [40, 174, 128],
            [41, 175, 127],
            [42, 176, 127],
            [44, 177, 126],
            [45, 178, 125],
            [46, 179, 124],
            [47, 180, 124],
            [49, 181, 123],
            [50, 182, 122],
            [52, 182, 121],
            [53, 183, 121],
            [55, 184, 120],
            [56, 185, 119],
            [58, 186, 118],
            [59, 187, 117],
            [61, 188, 116],
            [63, 188, 115],
            [64, 189, 114],
            [66, 190, 113],
            [68, 191, 112],
            [70, 192, 111],
            [72, 193, 110],
            [74, 193, 109],
            [76, 194, 108],
            [78, 195, 107],
            [80, 196, 106],
            [82, 197, 105],
            [84, 197, 104],
            [86, 198, 103],
            [88, 199, 101],
            [90, 200, 100],
            [92, 200, 99],
            [94, 201, 98],
            [96, 202, 96],
            [99, 203, 95],
            [101, 203, 94],
            [103, 204, 92],
            [105, 205, 91],
            [108, 205, 90],
            [110, 206, 88],
            [112, 207, 87],
            [115, 208, 86],
            [117, 208, 84],
            [119, 209, 83],
            [122, 209, 81],
            [124, 210, 80],
            [127, 211, 78],
            [129, 211, 77],
            [132, 212, 75],
            [134, 213, 73],
            [137, 213, 72],
            [139, 214, 70],
            [142, 214, 69],
            [144, 215, 67],
            [147, 215, 65],
            [149, 216, 64],
            [152, 216, 62],
            [155, 217, 60],
            [157, 217, 59],
            [160, 218, 57],
            [162, 218, 55],
            [165, 219, 54],
            [168, 219, 52],
            [170, 220, 50],
            [173, 220, 48],
            [176, 221, 47],
            [178, 221, 45],
            [181, 222, 43],
            [184, 222, 41],
            [186, 222, 40],
            [189, 223, 38],
            [192, 223, 37],
            [194, 223, 35],
            [197, 224, 33],
            [200, 224, 32],
            [202, 225, 31],
            [205, 225, 29],
            [208, 225, 28],
            [210, 226, 27],
            [213, 226, 26],
            [216, 226, 25],
            [218, 227, 25],
            [221, 227, 24],
            [223, 227, 24],
            [226, 228, 24],
            [229, 228, 25],
            [231, 228, 25],
            [234, 229, 26],
            [236, 229, 27],
            [239, 229, 28],
            [241, 229, 29],
            [244, 230, 30],
            [246, 230, 32],
            [248, 230, 33],
            [251, 231, 35],
            [253, 231, 37]
        ], dtype=np.uint8)
        
        # 정확히 256개 항목을 보장
        if len(colors) < 256:
            # 부족한 경우 보간
            from scipy.interpolate import interp1d
            x_old = np.linspace(0, 255, len(colors))
            x_new = np.linspace(0, 255, 256)
            f_r = interp1d(x_old, colors[:, 0], kind='linear')
            f_g = interp1d(x_old, colors[:, 1], kind='linear')
            f_b = interp1d(x_old, colors[:, 2], kind='linear')
            colors = np.stack([f_r(x_new), f_g(x_new), f_b(x_new)], axis=1).astype(np.uint8)
        elif len(colors) > 256:
            # 초과하는 경우 균등하게 샘플링
            indices = np.linspace(0, len(colors) - 1, 256).astype(int)
            colors = colors[indices]
        
        return colors
    
    def _get_magma_colormap(self) -> np.ndarray:
        """
        magma 컬러맵을 256x3 배열로 반환합니다.
        
        Returns:
            np.ndarray: (256, 3) RGB 컬러맵
        """
        # magma 색맵 정의 (256 단계)
        colors = np.array([
            [0, 0, 4],
            [1, 0, 5],
            [1, 1, 6],
            [1, 1, 8],
            [2, 1, 10],
            [2, 2, 12],
            [2, 2, 14],
            [3, 3, 16],
            [4, 3, 18],
            [4, 4, 20],
            [5, 4, 23],
            [6, 5, 25],
            [7, 5, 27],
            [8, 6, 29],
            [9, 7, 31],
            [10, 7, 34],
            [11, 8, 36],
            [12, 9, 38],
            [13, 10, 41],
            [14, 11, 43],
            [16, 11, 45],
            [17, 12, 47],
            [18, 13, 50],
            [20, 14, 52],
            [21, 14, 54],
            [22, 15, 57],
            [24, 16, 59],
            [25, 17, 61],
            [27, 17, 63],
            [28, 18, 66],
            [30, 19, 68],
            [31, 19, 70],
            [33, 20, 73],
            [35, 21, 75],
            [36, 21, 77],
            [38, 22, 79],
            [40, 22, 82],
            [41, 23, 84],
            [43, 24, 86],
            [45, 24, 88],
            [47, 25, 91],
            [49, 25, 93],
            [50, 26, 95],
            [52, 27, 97],
            [54, 27, 99],
            [56, 28, 102],
            [58, 28, 104],
            [60, 29, 106],
            [62, 29, 108],
            [64, 30, 110],
            [66, 30, 113],
            [68, 31, 115],
            [70, 31, 117],
            [72, 32, 119],
            [74, 32, 121],
            [76, 33, 124],
            [78, 33, 126],
            [80, 34, 128],
            [82, 34, 130],
            [84, 35, 132],
            [86, 35, 134],
            [88, 36, 137],
            [90, 36, 139],
            [92, 37, 141],
            [94, 37, 143],
            [96, 38, 145],
            [98, 38, 147],
            [100, 39, 149],
            [102, 39, 151],
            [104, 40, 154],
            [106, 40, 156],
            [108, 41, 158],
            [110, 41, 160],
            [112, 42, 162],
            [114, 42, 164],
            [116, 43, 166],
            [118, 43, 168],
            [120, 44, 170],
            [122, 44, 172],
            [124, 45, 174],
            [126, 46, 176],
            [128, 46, 178],
            [130, 47, 180],
            [132, 47, 182],
            [134, 48, 184],
            [136, 48, 186],
            [137, 49, 188],
            [139, 49, 190],
            [141, 50, 192],
            [143, 50, 194],
            [145, 51, 196],
            [147, 51, 198],
            [149, 52, 200],
            [151, 53, 201],
            [153, 53, 203],
            [155, 54, 205],
            [157, 54, 207],
            [159, 55, 209],
            [161, 55, 211],
            [163, 56, 213],
            [165, 57, 214],
            [167, 57, 216],
            [169, 58, 218],
            [171, 58, 220],
            [173, 59, 221],
            [175, 60, 223],
            [177, 60, 225],
            [179, 61, 227],
            [181, 61, 228],
            [183, 62, 230],
            [185, 63, 231],
            [187, 63, 233],
            [189, 64, 235],
            [191, 65, 236],
            [193, 65, 238],
            [195, 66, 239],
            [197, 67, 241],
            [199, 68, 242],
            [201, 68, 244],
            [203, 69, 245],
            [204, 70, 247],
            [206, 70, 248],
            [208, 71, 249],
            [210, 72, 251],
            [212, 73, 252],
            [214, 74, 253],
            [216, 74, 255],
            [218, 75, 255],
            [220, 76, 255],
            [222, 77, 255],
            [223, 78, 255],
            [225, 79, 255],
            [227, 80, 255],
            [229, 81, 255],
            [231, 82, 255],
            [233, 83, 255],
            [234, 85, 255],
            [236, 86, 254],
            [238, 87, 254],
            [240, 88, 254],
            [241, 89, 253],
            [243, 90, 253],
            [245, 92, 252],
            [246, 93, 252],
            [248, 94, 251],
            [249, 96, 251],
            [251, 97, 250],
            [252, 99, 250],
            [253, 100, 249],
            [255, 102, 248],
            [255, 103, 247],
            [255, 105, 247],
            [255, 106, 246],
            [255, 108, 245],
            [255, 110, 244],
            [255, 111, 243],
            [255, 113, 243],
            [255, 115, 242],
            [254, 116, 241],
            [254, 118, 240],
            [254, 120, 239],
            [254, 121, 238],
            [254, 123, 237],
            [254, 125, 236],
            [254, 126, 235],
            [253, 128, 234],
            [253, 130, 233],
            [253, 132, 231],
            [253, 133, 230],
            [253, 135, 229],
            [252, 137, 228],
            [252, 138, 227],
            [252, 140, 226],
            [252, 142, 224],
            [251, 144, 223],
            [251, 145, 222],
            [251, 147, 221],
            [250, 149, 220],
            [250, 150, 218],
            [250, 152, 217],
            [249, 154, 216],
            [249, 155, 215],
            [249, 157, 213],
            [248, 159, 212],
            [248, 160, 211],
            [247, 162, 210],
            [247, 164, 208],
            [246, 165, 207],
            [246, 167, 206],
            [245, 169, 204],
            [245, 170, 203],
            [244, 172, 202],
            [244, 174, 200],
            [243, 175, 199],
            [243, 177, 198],
            [242, 178, 196],
            [242, 180, 195],
            [241, 182, 194],
            [241, 183, 192],
            [240, 185, 191],
            [240, 186, 190],
            [239, 188, 188],
            [238, 190, 187],
            [238, 191, 186],
            [237, 193, 184],
            [237, 194, 183],
            [236, 196, 182],
            [235, 198, 180],
            [235, 199, 179],
            [234, 201, 178],
            [233, 202, 176],
            [233, 204, 175],
            [232, 205, 174],
            [231, 207, 172],
            [231, 208, 171],
            [230, 210, 170],
            [229, 211, 168],
            [229, 213, 167],
            [228, 214, 166],
            [227, 216, 164],
            [227, 217, 163],
            [226, 219, 162],
            [225, 220, 161],
            [224, 222, 159],
            [224, 223, 158],
            [223, 225, 157],
            [222, 226, 155],
            [222, 228, 154],
            [221, 229, 153],
            [220, 231, 152],
            [219, 232, 151],
            [219, 233, 149],
            [218, 235, 148],
            [217, 236, 147],
            [216, 238, 146],
            [216, 239, 145],
            [215, 240, 144],
            [214, 242, 142],
            [213, 243, 141],
            [213, 244, 140],
            [212, 246, 139],
            [211, 247, 138],
            [210, 248, 137],
            [210, 250, 136],
            [209, 251, 135],
            [208, 252, 134],
            [208, 253, 133],
            [207, 255, 132]
        ], dtype=np.uint8)
        
        # 정확히 256개 항목을 보장
        if len(colors) < 256:
            # 부족한 경우 보간
            from scipy.interpolate import interp1d
            x_old = np.linspace(0, 255, len(colors))
            x_new = np.linspace(0, 255, 256)
            f_r = interp1d(x_old, colors[:, 0], kind='linear')
            f_g = interp1d(x_old, colors[:, 1], kind='linear')
            f_b = interp1d(x_old, colors[:, 2], kind='linear')
            colors = np.stack([f_r(x_new), f_g(x_new), f_b(x_new)], axis=1).astype(np.uint8)
        elif len(colors) > 256:
            # 초과하는 경우 균등하게 샘플링
            indices = np.linspace(0, len(colors) - 1, 256).astype(int)
            colors = colors[indices]
        
        return colors

