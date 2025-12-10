#!/usr/bin/env python3
"""
MARG Spectrogram Viewer 아이콘 생성 스크립트
MSV 로고를 생성합니다.
"""

import numpy as np
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
import matplotlib.patheffects as path_effects
from PIL import Image, ImageDraw

def create_msv_icon(size=1024, output_path='icon.png'):
    """
    MSV 로고 아이콘을 생성합니다.
    
    Args:
        size: 아이콘 크기 (정사각형)
        output_path: 출력 파일 경로
    """
    # Figure 생성 (정사각형 비율 강제)
    dpi = 100
    fig_size = size / dpi
    fig = plt.figure(figsize=(fig_size, fig_size), dpi=dpi)
    ax = fig.add_subplot(111, aspect='equal')
    
    # 축 제거 및 여백 제거
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis('off')
    ax.margins(0)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    
    # 배경 그라디언트 생성 (magma colormap)
    gradient = np.linspace(0, 1, 256).reshape(256, 1)
    gradient = np.repeat(gradient, 256, axis=1)
    
    # magma 컬러맵 적용
    extent = [0, 1, 0, 1]
    ax.imshow(gradient, aspect='auto', cmap='magma', extent=extent, alpha=0.9)
    
    # 스펙트로그램 웨이브 라인 추가
    num_lines = 15
    for i in range(num_lines):
        x = np.linspace(0.1, 0.9, 100)
        y_base = 0.3 + (i / num_lines) * 0.4
        y = y_base + 0.03 * np.sin(x * 10 + i * 0.5)
        ax.plot(x, y, color='white', alpha=0.15, linewidth=1.5)
    
    # MSV 텍스트 추가 (검은색)
    text = ax.text(
        0.5, 0.5, 'MSV',
        fontsize=200,
        fontweight='bold',
        ha='center',
        va='center',
        color='black',
        family='sans-serif'
    )
    
    # 임시 파일로 저장 (정사각형 비율 유지)
    temp_output = output_path.replace('.png', '_temp.png')
    fig.savefig(temp_output, dpi=dpi, transparent=False, facecolor='none', bbox_inches=None, pad_inches=0)
    plt.close(fig)
    
    # PIL로 둥근 모서리 적용
    img = Image.open(temp_output)
    
    # 정사각형으로 크롭 (필요시)
    width, height = img.size
    if width != height:
        min_size = min(width, height)
        left = (width - min_size) // 2
        top = (height - min_size) // 2
        img = img.crop((left, top, left + min_size, top + min_size))
    
    # 원하는 크기로 리사이즈
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    
    # 둥근 모서리 마스크 생성
    mask = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(mask)
    corner_radius = size // 5  # 모서리 반경 (크기의 20%)
    draw.rounded_rectangle([(0, 0), (size, size)], radius=corner_radius, fill=255)
    
    # RGB 이미지로 변환 (알파 채널 없이)
    img = img.convert('RGB')
    
    # 마스크 적용 (RGBA로 변환)
    img_with_alpha = Image.new('RGBA', (size, size), (255, 255, 255, 0))
    img_with_alpha.paste(img, (0, 0))
    img_with_alpha.putalpha(mask)
    
    # 저장
    img_with_alpha.save(output_path, 'PNG')
    
    # 임시 파일 삭제
    os.remove(temp_output)
    
    print(f"✅ 아이콘 생성 완료: {output_path}")
    print(f"   크기: {size}x{size}")
    
    # 메인 아이콘을 열어서 다양한 크기로 리사이즈
    # (이렇게 하면 모든 크기에서 비율이 동일하게 유지됨)
    main_icon = Image.open(output_path)
    
    sizes = [16, 32, 64, 128, 256, 512, 1024]
    for s in sizes:
        # 리사이즈
        resized = main_icon.resize((s, s), Image.Resampling.LANCZOS)
        
        # 저장
        resized.save(f'icon_{s}x{s}.png', 'PNG')
    
    print(f"✅ 다양한 크기의 아이콘 생성 완료: icon_16x16.png ~ icon_1024x1024.png")

if __name__ == '__main__':
    print("🎨 MARG Spectrogram Viewer 아이콘 생성 중...")
    create_msv_icon(size=1024, output_path='icon.png')
    print("\n✅ 모든 아이콘 생성 완료!")
    print("\n📦 다음 단계:")
    print("   1. icon.png 확인")
    print("   2. 맥용 .icns 파일 생성: ./build_mac_app.sh")

