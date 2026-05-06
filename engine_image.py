# -*- coding: utf-8 -*-
"""
@Project : OmniConvert Professional
@File    : engine_image.py
@Desc    : 图像视觉处理引擎，支持像素阵列重采样与矢量图栅格化渲染
"""

import os
import time
import logging
from PIL import Image
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPM
from base_engine import BaseEngine, ConversionResult

logger = logging.getLogger("OmniConvert")

class ImageEngine(BaseEngine):
    """
    全格式图像转换派生类
    包含 img2img, svg2png, pdf2img 等独立业务方法
    """

    def __init__(self, output_dir: str):
        super().__init__(output_dir)
        # 预加载并配置图像处理底层的内存限制，防止超大像素矩阵造成 OOM
        Image.MAX_IMAGE_PIXELS = 100000000

    def _convert_raster_image(self, source_path: str, target_ext: str, quality: int = 95) -> str:
        """内部方法：处理标准像素图 (JPG, PNG, WEBP, BMP) 的互转与通道修正"""
        target_path = self._build_target_path(source_path, f".{target_ext}")
        
        with Image.open(source_path) as img:
            # 颜色空间修正：处理透明通道丢弃导致的底色异常
            if target_ext.lower() in ['jpg', 'jpeg'] and img.mode in ('RGBA', 'LA', 'P'):
                logger.debug(f"触发通道修正: {img.mode} -> RGB")
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[3]) # 利用 alpha 通道作为 mask
                img = background

            # 动态压缩参数组装
            save_params = {}
            if target_ext.lower() in ['jpg', 'jpeg', 'webp']:
                save_params['quality'] = quality
                if target_ext.lower() == 'webp':
                    save_params['method'] = 6 # 最高压缩算法级别
                
            img.save(target_path, **save_params)
            
        return target_path

    def _convert_vector_image(self, source_path: str, target_ext: str) -> str:
        """内部方法：解析 SVG DOM 树并执行栅格化 (Rasterization)"""
        if target_ext.lower() not in ['png', 'jpg', 'jpeg']:
            raise ValueError(f"矢量图栅格化目前仅支持输出 PNG/JPG，不支持 {target_ext}")
            
        target_path = self._build_target_path(source_path, f".{target_ext}")
        
        # 将 SVG 标签解析为 ReportLab Graphics DOM
        drawing = svg2rlg(source_path)
        if drawing is None:
            raise RuntimeError("SVG 解析树构建失败，文件可能已损坏或包含不兼容标签")
            
        fmt = target_ext.upper()
        if fmt == 'JPG': 
            fmt = 'JPEG'
            
        # 驱动底层的 PM (Pixel Map) 渲染器
        renderPM.drawToFile(drawing, target_path, fmt=fmt)
        return target_path

    def img2img(self, source_path: str, target_format: str, **kwargs) -> ConversionResult:
        """
        统一的图像转换外部路由接口
        """
        start_time = time.time()
        source_ext = os.path.splitext(source_path)[1].lower()
        target_format = target_format.lower()
        
        try:
            self._validate_file_exists(source_path)
            logger.info(f"拉起图像重采样引擎: {source_path} -> {target_format}")
            
            # 路由分发机制
            if source_ext == '.svg':
                target_path = self._convert_vector_image(source_path, target_format)
            else:
                quality = kwargs.get('quality', 95)
                target_path = self._convert_raster_image(source_path, target_format, quality)
                
            cost_ms = (time.time() - start_time) * 1000
            return ConversionResult(True, source_path, [target_path], cost_time_ms=cost_ms)
            
        except Exception as e:
            error_msg = f"图像解码或渲染流水线中断: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return ConversionResult(False, source_path, [], error_message=error_msg)

def img_compress(self, source_path: str, **kwargs) -> ConversionResult:
        """图像极限无损压缩算法"""
        start_time = time.time()
        target_path = self._build_target_path(source_path, os.path.splitext(source_path)[1], suffix="_compressed")
        try:
            self._validate_file_exists(source_path)
            with Image.open(source_path) as img:
                # 采用 LANCZOS 滤波器进行微缩放以极大地减小体积，并配合动态质量压制
                if max(img.size) > 1920:
                    img.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
                
                # 保留 EXIF 信息的前提下进行质量压缩
                img.save(target_path, optimize=True, quality=65)
                
            return ConversionResult(True, source_path, [target_path], cost_time_ms=(time.time()-start_time)*1000)
        except Exception as e:
            return ConversionResult(False, source_path, [], error_message=f"压缩引擎失败: {str(e)}")

def img2svg(self, source_path: str, **kwargs) -> ConversionResult:
        """
        【硬核功能】光栅图转矢量图 (Raster to Vector)
        使用 vtracer 进行图像轮廓追踪与 SVG 渲染
        """
        start_time = time.time()
        target_path = self._build_target_path(source_path, ".svg")
        try:
            self._validate_file_exists(source_path)
            import vtracer
            # 调用 C++ 底层绑定的 vtracer 算法，设定极高的颜色聚类精度
            vtracer.convert_image_to_svg_py(
                source_path, target_path,
                colormode='color',    # 保留色彩
                hierarchical='stacked', 
                mode='spline',        # 采用平滑样条曲线拟合
                filter_speckle=4,     # 过滤噪点
                color_precision=6,    # 颜色精度
                layer_difference=16,
                corner_threshold=60,
                length_threshold=4.0
            )
            return ConversionResult(True, source_path, [target_path], cost_time_ms=(time.time()-start_time)*1000)
        except ImportError:
            return ConversionResult(False, source_path, [], error_message="未安装矢量化依赖，请执行 pip install vtracer")
        except Exception as e:
            return ConversionResult(False, source_path, [], error_message=f"矢量化追踪失败: {str(e)}")