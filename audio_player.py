"""
오디오 로드 및 재생 제어 모듈

이 모듈은 오디오 파일을 로드하고, sounddevice를 사용하여 재생/일시정지/정지를
제어하며, 현재 재생 위치를 추적하는 기능을 제공합니다.
"""

import numpy as np
import soundfile as sf
import sounddevice as sd
import librosa
from PySide6.QtCore import QObject, Signal, QTimer


class AudioPlayer(QObject):
    """
    오디오 파일 재생을 관리하는 클래스
    
    Signals:
        position_changed: 재생 위치가 변경될 때 발생 (현재 시간(초) 전달)
        playback_finished: 재생이 끝났을 때 발생
        audio_loaded: 오디오 파일이 로드되었을 때 발생 (파일명, 길이(초) 전달)
    """
    
    position_changed = Signal(float)  # 현재 재생 시간 (초)
    playback_finished = Signal()
    audio_loaded = Signal(str, float)  # 파일명, 길이(초)
    
    def __init__(self):
        super().__init__()
        
        # 오디오 데이터
        self.audio_data = None
        self.sample_rate = None
        self.duration = 0.0
        self.filename = ""
        
        # 재생 상태
        self.is_playing = False
        self.is_paused = False
        self.current_frame = 0
        
        # sounddevice 스트림
        self.stream = None
        
        # 재생 위치 업데이트 타이머 (50ms 간격)
        self.timer = QTimer()
        self.timer.setInterval(50)
        self.timer.timeout.connect(self._update_position)
        
    def load_audio(self, filepath: str) -> bool:
        """
        오디오 파일을 로드합니다.
        
        Args:
            filepath: 오디오 파일 경로
            
        Returns:
            bool: 로드 성공 여부
            
        Raises:
            Exception: 파일 로드 실패 시
        """
        try:
            # 오디오 파일 로드 (librosa 사용)
            self.audio_data, self.sample_rate = librosa.load(filepath, sr=None, mono=False)
            
            # 스테레오를 모노로 변환 (필요시)
            if len(self.audio_data.shape) > 1:
                self.audio_data = librosa.to_mono(self.audio_data)
            
            # 길이 계산
            self.duration = len(self.audio_data) / self.sample_rate
            self.filename = filepath.split('/')[-1]
            
            # 재생 상태 초기화
            self.current_frame = 0
            self.is_playing = False
            self.is_paused = False
            
            # 시그널 발생
            self.audio_loaded.emit(self.filename, self.duration)
            
            return True
            
        except Exception as e:
            raise Exception(f"오디오 파일 로드 실패: {str(e)}")
    
    def play(self):
        """오디오 재생을 시작하거나 일시정지를 해제합니다."""
        if self.audio_data is None:
            return
        
        if self.is_paused:
            # 일시정지 해제
            self.is_paused = False
            self.is_playing = True
            self.timer.start()
            if self.stream:
                self.stream.start()
        else:
            # 새로 재생 시작
            self.is_playing = True
            self.is_paused = False
            self._start_playback()
            self.timer.start()
    
    def pause(self):
        """재생을 일시정지합니다."""
        if self.is_playing:
            self.is_playing = False
            self.is_paused = True
            self.timer.stop()
            if self.stream:
                self.stream.stop()
    
    def stop(self):
        """재생을 정지하고 처음으로 되돌립니다."""
        self.is_playing = False
        self.is_paused = False
        self.current_frame = 0
        self.timer.stop()
        
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        self.position_changed.emit(0.0)
    
    def seek(self, time_sec: float):
        """
        특정 시간으로 재생 위치를 이동합니다.
        
        Args:
            time_sec: 이동할 시간 (초)
        """
        if self.audio_data is None:
            return
        
        # 범위 제한
        time_sec = max(0.0, min(time_sec, self.duration))
        
        # 프레임 계산
        self.current_frame = int(time_sec * self.sample_rate)
        
        # 재생 중이면 스트림 재시작
        if self.is_playing and not self.is_paused:
            self.stop()
            self.play()
        
        self.position_changed.emit(time_sec)
    
    def get_current_time(self) -> float:
        """
        현재 재생 시간을 반환합니다.
        
        Returns:
            float: 현재 재생 시간 (초)
        """
        if self.audio_data is None:
            return 0.0
        return self.current_frame / self.sample_rate
    
    def get_duration(self) -> float:
        """
        오디오 길이를 반환합니다.
        
        Returns:
            float: 오디오 길이 (초)
        """
        return self.duration
    
    def _start_playback(self):
        """sounddevice를 사용하여 재생을 시작합니다."""
        if self.stream:
            self.stream.close()
        
        # 재생할 오디오 데이터 준비
        remaining_data = self.audio_data[self.current_frame:]
        
        def callback(outdata, frames, time_info, status):
            """sounddevice 콜백 함수"""
            if status:
                print(f"sounddevice status: {status}")
            
            # 재생할 데이터 가져오기
            chunk_size = frames
            start = self.current_frame
            end = start + chunk_size
            
            if end > len(self.audio_data):
                # 오디오 끝에 도달
                chunk = self.audio_data[start:]
                outdata[:len(chunk), 0] = chunk
                outdata[len(chunk):, 0] = 0
                self.current_frame = len(self.audio_data)
                raise sd.CallbackStop()
            else:
                outdata[:, 0] = self.audio_data[start:end]
                self.current_frame = end
        
        def finished_callback():
            """재생 완료 콜백"""
            self.is_playing = False
            self.timer.stop()
            self.playback_finished.emit()
        
        try:
            self.stream = sd.OutputStream(
                samplerate=self.sample_rate,
                channels=1,
                callback=callback,
                finished_callback=finished_callback
            )
            self.stream.start()
        except Exception as e:
            raise Exception(f"오디오 재생 실패: {str(e)}")
    
    def _update_position(self):
        """타이머에 의해 호출되어 재생 위치를 업데이트합니다."""
        if self.is_playing and not self.is_paused:
            current_time = self.get_current_time()
            self.position_changed.emit(current_time)
            
            # 끝에 도달했는지 확인
            if current_time >= self.duration:
                self.stop()
                self.playback_finished.emit()

