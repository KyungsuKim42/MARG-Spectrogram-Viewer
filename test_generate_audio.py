"""
테스트용 오디오 파일 생성 스크립트

간단한 사인파와 화이트 노이즈를 조합한 테스트 오디오를 생성합니다.
"""

import numpy as np
import soundfile as sf


def generate_test_audio(
    filename: str = "test_audio.wav",
    duration: float = 10.0,
    sample_rate: int = 44100
):
    """
    테스트용 오디오 파일을 생성합니다.
    
    Args:
        filename: 출력 파일명
        duration: 길이 (초)
        sample_rate: 샘플링 레이트
    """
    # 시간 축 생성
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 여러 주파수의 사인파 조합
    frequencies = [220, 440, 880, 1760]  # A3, A4, A5, A6
    audio = np.zeros_like(t)
    
    for i, freq in enumerate(frequencies):
        # 각 주파수가 순차적으로 나타나도록
        start_time = i * (duration / len(frequencies))
        end_time = (i + 1) * (duration / len(frequencies))
        
        start_idx = int(start_time * sample_rate)
        end_idx = int(end_time * sample_rate)
        
        # 사인파 생성
        segment = np.sin(2 * np.pi * freq * t[start_idx:end_idx])
        
        # 페이드 인/아웃 적용
        fade_samples = int(0.1 * sample_rate)
        fade_in = np.linspace(0, 1, fade_samples)
        fade_out = np.linspace(1, 0, fade_samples)
        
        segment[:fade_samples] *= fade_in
        segment[-fade_samples:] *= fade_out
        
        audio[start_idx:end_idx] += segment * 0.3
    
    # 약간의 노이즈 추가 (더 흥미로운 스펙트로그램)
    noise = np.random.normal(0, 0.05, audio.shape)
    audio += noise
    
    # 정규화
    audio = audio / np.max(np.abs(audio)) * 0.9
    
    # 저장
    sf.write(filename, audio, sample_rate)
    print(f"테스트 오디오 파일 생성 완료: {filename}")
    print(f"길이: {duration}초, 샘플링 레이트: {sample_rate} Hz")


def generate_chirp_audio(
    filename: str = "test_chirp.wav",
    duration: float = 5.0,
    sample_rate: int = 44100,
    f0: float = 100,
    f1: float = 8000
):
    """
    주파수가 변하는 처프(chirp) 신호를 생성합니다.
    스펙트로그램 테스트에 유용합니다.
    
    Args:
        filename: 출력 파일명
        duration: 길이 (초)
        sample_rate: 샘플링 레이트
        f0: 시작 주파수
        f1: 끝 주파수
    """
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 선형 처프 (주파수가 선형적으로 증가)
    phase = 2 * np.pi * (f0 * t + (f1 - f0) * t**2 / (2 * duration))
    audio = np.sin(phase)
    
    # 엔벨로프 적용
    envelope = np.exp(-t / duration * 0.5)  # 서서히 감소
    audio = audio * envelope * 0.8
    
    # 저장
    sf.write(filename, audio, sample_rate)
    print(f"처프 오디오 파일 생성 완료: {filename}")
    print(f"주파수 범위: {f0} Hz ~ {f1} Hz")


def generate_musical_scale(
    filename: str = "test_scale.wav",
    sample_rate: int = 44100
):
    """
    음계를 연주하는 오디오를 생성합니다.
    
    Args:
        filename: 출력 파일명
        sample_rate: 샘플링 레이트
    """
    # C 메이저 스케일 (C4-C5)
    frequencies = [
        261.63,  # C4
        293.66,  # D4
        329.63,  # E4
        349.23,  # F4
        392.00,  # G4
        440.00,  # A4
        493.88,  # B4
        523.25,  # C5
    ]
    
    note_duration = 0.5  # 각 음표 길이 (초)
    total_duration = len(frequencies) * note_duration
    
    audio = np.array([])
    
    for freq in frequencies:
        t = np.linspace(0, note_duration, int(sample_rate * note_duration))
        
        # 기본음 + 배음 (더 풍부한 소리)
        note = (
            np.sin(2 * np.pi * freq * t) * 0.5 +
            np.sin(2 * np.pi * freq * 2 * t) * 0.2 +
            np.sin(2 * np.pi * freq * 3 * t) * 0.1
        )
        
        # ADSR 엔벨로프
        attack = int(0.05 * sample_rate)
        decay = int(0.1 * sample_rate)
        release = int(0.1 * sample_rate)
        
        envelope = np.ones_like(note)
        envelope[:attack] = np.linspace(0, 1, attack)
        envelope[attack:attack+decay] = np.linspace(1, 0.7, decay)
        envelope[-release:] = np.linspace(0.7, 0, release)
        
        note *= envelope
        audio = np.concatenate([audio, note])
    
    # 정규화
    audio = audio / np.max(np.abs(audio)) * 0.9
    
    # 저장
    sf.write(filename, audio, sample_rate)
    print(f"음계 오디오 파일 생성 완료: {filename}")
    print(f"음표 개수: {len(frequencies)}, 총 길이: {total_duration}초")


if __name__ == "__main__":
    print("테스트 오디오 파일 생성 중...\n")
    
    # 세 가지 테스트 파일 생성
    generate_test_audio("test_audio.wav", duration=10.0)
    print()
    generate_chirp_audio("test_chirp.wav", duration=5.0)
    print()
    generate_musical_scale("test_scale.wav")
    
    print("\n모든 테스트 파일 생성 완료!")
    print("Spectrogram Viewer로 드래그 앤 드롭해서 테스트해 보세요.")

