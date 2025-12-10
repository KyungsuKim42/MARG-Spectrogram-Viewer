"""
비디오 렌더링 및 인코딩 모듈

이 모듈은 스펙트로그램 애니메이션을 비디오 파일로 내보내는 기능을 제공합니다.
"""

import numpy as np
import subprocess
import os
import tempfile
from typing import Callable, Optional
from PySide6.QtCore import QObject, Signal, QThread


class VideoExportThread(QThread):
    """
    비디오 내보내기를 백그라운드 스레드에서 수행하는 클래스
    
    Signals:
        progress: 진행률 업데이트 (0-100)
        finished: 내보내기 완료
        error: 에러 발생 (에러 메시지)
    """
    
    progress = Signal(int)
    finished = Signal()
    error = Signal(str)
    
    def __init__(
        self,
        audio_path: str,
        output_path: str,
        get_frame_func: Callable[[float], np.ndarray],
        duration: float,
        fps: int,
        width: int,
        height: int,
        output_format: str,
        quality: str
    ):
        """
        Args:
            audio_path: 오디오 파일 경로
            output_path: 출력 비디오 파일 경로
            get_frame_func: 특정 시간의 프레임을 반환하는 함수
            duration: 오디오 길이 (초)
            fps: 프레임 레이트
            width: 비디오 가로 크기
            height: 비디오 세로 크기
            output_format: 출력 포맷 ('mp4' 또는 'mov')
            quality: 품질 ('low', 'medium', 'high')
        """
        super().__init__()
        
        self.audio_path = audio_path
        self.output_path = output_path
        self.get_frame_func = get_frame_func
        self.duration = duration
        self.fps = fps
        self.width = width
        self.height = height
        self.output_format = output_format
        self.quality = quality
        self.cancelled = False
    
    def cancel(self):
        """내보내기를 취소합니다."""
        self.cancelled = True
    
    def run(self):
        """스레드 실행 메서드"""
        try:
            self._export_video()
            if not self.cancelled:
                self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))
    
    def _export_video(self):
        """비디오를 렌더링하고 인코딩합니다."""
        # FFmpeg 설치 확인
        if not self._check_ffmpeg():
            raise Exception(
                "FFmpeg가 설치되어 있지 않습니다.\n\n"
                "터미널에서 다음 명령어로 설치하세요:\n"
                "brew install ffmpeg"
            )
        
        # 전체 프레임 수 계산
        total_frames = int(self.duration * self.fps)
        
        # 임시 디렉토리 생성 (프레임 저장용)
        with tempfile.TemporaryDirectory() as temp_dir:
            # 프레임 렌더링
            for frame_idx in range(total_frames):
                if self.cancelled:
                    return
                
                # 현재 시간 계산
                time = frame_idx / self.fps
                
                # 프레임 생성
                frame = self.get_frame_func(time)
                
                # 프레임 저장 (PNG)
                frame_path = os.path.join(temp_dir, f"frame_{frame_idx:06d}.png")
                self._save_frame(frame, frame_path)
                
                # 진행률 업데이트 (0-90%)
                progress = int((frame_idx + 1) / total_frames * 90)
                self.progress.emit(progress)
            
            if self.cancelled:
                return
            
            # FFmpeg로 비디오 인코딩 (90-100%)
            self.progress.emit(91)
            self._encode_video(temp_dir, total_frames)
            self.progress.emit(100)
    
    def _save_frame(self, frame: np.ndarray, filepath: str):
        """
        프레임을 PNG 파일로 저장합니다.
        
        Args:
            frame: RGB 이미지 배열 (height, width, 3)
            filepath: 저장 경로
        """
        from PIL import Image
        img = Image.fromarray(frame, mode='RGB')
        img.save(filepath)
    
    def _encode_video(self, frames_dir: str, total_frames: int):
        """
        FFmpeg를 사용하여 프레임들을 비디오로 인코딩합니다.
        
        Args:
            frames_dir: 프레임 이미지들이 저장된 디렉토리
            total_frames: 전체 프레임 수
        """
        # 품질 설정
        quality_settings = {
            'low': {'crf': '28', 'preset': 'fast'},
            'medium': {'crf': '23', 'preset': 'medium'},
            'high': {'crf': '18', 'preset': 'slow'}
        }
        
        settings = quality_settings.get(self.quality, quality_settings['medium'])
        
        # 코덱 설정
        if self.output_format == 'mov':
            # ProRes (mov)
            codec = 'prores_ks'
            profile = '-profile:v 3'  # ProRes 422 HQ
            extra_args = ['-pix_fmt', 'yuv422p10le']
        else:
            # H.264 (mp4)
            codec = 'libx264'
            profile = f"-crf {settings['crf']} -preset {settings['preset']}"
            extra_args = ['-pix_fmt', 'yuv420p']
        
        # FFmpeg 명령어 구성
        frame_pattern = os.path.join(frames_dir, 'frame_%06d.png')
        
        cmd = [
            'ffmpeg',
            '-y',  # 덮어쓰기
            '-framerate', str(self.fps),
            '-i', frame_pattern,
            '-i', self.audio_path,
            '-c:v', codec,
        ]
        
        # 프로파일 및 추가 인자
        if self.output_format == 'mov':
            cmd.extend(['-profile:v', '3'])
        else:
            cmd.extend(['-crf', settings['crf'], '-preset', settings['preset']])
        
        cmd.extend(extra_args)
        cmd.extend([
            '-c:a', 'aac',
            '-b:a', '192k',
            '-shortest',  # 오디오와 비디오 중 짧은 것에 맞춤
            self.output_path
        ])
        
        # FFmpeg 실행
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"FFmpeg 인코딩 실패:\n{stderr}")
                
        except FileNotFoundError:
            raise Exception("FFmpeg를 찾을 수 없습니다.")
    
    def _check_ffmpeg(self) -> bool:
        """
        FFmpeg가 설치되어 있는지 확인합니다.
        
        Returns:
            bool: FFmpeg 설치 여부
        """
        try:
            subprocess.run(
                ['ffmpeg', '-version'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False


class VideoExporter(QObject):
    """
    비디오 내보내기를 관리하는 클래스
    
    Signals:
        progress: 진행률 업데이트 (0-100)
        finished: 내보내기 완료
        error: 에러 발생 (에러 메시지)
    """
    
    progress = Signal(int)
    finished = Signal()
    error = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.export_thread = None
    
    def export(
        self,
        audio_path: str,
        output_path: str,
        get_frame_func: Callable[[float], np.ndarray],
        duration: float,
        fps: int = 30,
        width: int = 800,
        height: int = 600,
        output_format: str = 'mp4',
        quality: str = 'medium'
    ):
        """
        비디오 내보내기를 시작합니다.
        
        Args:
            audio_path: 오디오 파일 경로
            output_path: 출력 비디오 파일 경로
            get_frame_func: 특정 시간의 프레임을 반환하는 함수
            duration: 오디오 길이 (초)
            fps: 프레임 레이트 (기본 30)
            width: 비디오 가로 크기 (기본 800)
            height: 비디오 세로 크기 (기본 600)
            output_format: 출력 포맷 ('mp4' 또는 'mov', 기본 'mp4')
            quality: 품질 ('low', 'medium', 'high', 기본 'medium')
        """
        # 기존 스레드가 실행 중이면 취소
        if self.export_thread and self.export_thread.isRunning():
            self.export_thread.cancel()
            self.export_thread.wait()
        
        # 새 스레드 생성
        self.export_thread = VideoExportThread(
            audio_path=audio_path,
            output_path=output_path,
            get_frame_func=get_frame_func,
            duration=duration,
            fps=fps,
            width=width,
            height=height,
            output_format=output_format,
            quality=quality
        )
        
        # 시그널 연결
        self.export_thread.progress.connect(self.progress.emit)
        self.export_thread.finished.connect(self.finished.emit)
        self.export_thread.error.connect(self.error.emit)
        
        # 스레드 시작
        self.export_thread.start()
    
    def cancel(self):
        """현재 내보내기를 취소합니다."""
        if self.export_thread and self.export_thread.isRunning():
            self.export_thread.cancel()
            self.export_thread.wait()

