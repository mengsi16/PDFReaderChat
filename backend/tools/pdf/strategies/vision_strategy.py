"""
PDF视觉策略 - 使用多模态AI理解PDF内容
基于pdf2image将PDF转换为图片，然后返回图像数据供多模态模型处理
"""

import os
import io
import base64
from typing import Dict, Any, List
try:
    from .base_strategy import ProcessingStrategy
except ImportError:
    from base_strategy import ProcessingStrategy

try:
    from PIL import Image
    import pdf2image
    VISION_AVAILABLE = True
except ImportError:
    VISION_AVAILABLE = False


class VisionStrategy(ProcessingStrategy):
    """PDF视觉策略 - 使用多模态AI理解PDF内容"""
    
    def __init__(self):
        super().__init__()
        self.name = "vision"
        self.description = "将PDF转换为图像，供视觉AI模型处理"
        
        if not VISION_AVAILABLE:
            raise ImportError("视觉处理依赖库未安装，请运行: pip install pdf2image Pillow")
    
    async def process(self, file_path: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        将PDF转换为图片
        
        Args:
            file_path: PDF文件路径
            config: 处理配置，可包含:
                - dpi: 图像DPI (默认200)
                - max_pages: 最大页数限制 (默认10)
                - image_format: 图像格式 (默认'PNG')
        
        Returns:
            处理结果，content为图像对象列表
        """
        try:
            if not os.path.exists(file_path):
                return {
                    "success": False,
                    "error": f"文件不存在: {file_path}",
                    "content": [],
                    "metadata": {
                        "file_path": file_path,
                        "strategy": self.name,
                        "page_count": 0
                    }
                }
            
            # 配置参数
            config = config or {}
            dpi = config.get("dpi", 200)
            max_pages = config.get("max_pages", 20)
            image_format = config.get("image_format", "PNG")
            
            # 将PDF转换为图片
            images = pdf2image.convert_from_path(file_path, dpi=dpi)
            total_pages = len(images)
            
            # 限制页数
            if max_pages and total_pages > max_pages:
                images = images[:max_pages]
                limited_pages = max_pages
            else:
                limited_pages = total_pages
            
            # 将所有页面转换为base64编码的图像对象
            image_contents = []
            
            for page_num, image in enumerate(images, 1):
                # 将图片转换为base64
                img_bytes = io.BytesIO()
                image.save(img_bytes, format=image_format)
                img_base64 = base64.b64encode(img_bytes.getvalue()).decode()
                
                # 创建OpenAI视觉API兼容的图像对象
                image_contents.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/{image_format.lower()};base64,{img_base64}"
                    }
                })
            
            return {
                "success": True,
                "content": image_contents,  # 返回图片对象列表，供多模态模型使用
                "metadata": {
                    "file_path": file_path,
                    "page_count": total_pages,
                    "processed_pages": limited_pages,
                    "strategy": self.name,
                    "image_format": image_format.lower(),
                    "dpi": dpi,
                    "max_pages_limit": max_pages
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"PDF视觉处理失败: {str(e)}",
                "content": [],
                "metadata": {
                    "file_path": file_path,
                    "strategy": self.name,
                    "page_count": 0
                }
            }

if __name__ == '__main__':
    import asyncio
    import pprint

    async def main():
        # --- 测试配置 ---
        # 请将此路径替换为您的测试PDF文件路径
        test_pdf_path = r"E:\PycharmProject\PDFReader\uploads\5d8f3d0f-c6f2-4252-8cf3-aef159a14a20.pdf"
        
        config = {
            "dpi": 150,
            "max_pages": 20,
            "image_format": "JPEG"
        }
        # -----------------
        
        print("--- VisionStrategy 测试 ---")
        if not os.path.exists(test_pdf_path):
            print(f"\n错误: 测试文件不存在 -> '{test_pdf_path}'")
            print("请在代码中设置正确的文件路径后重试。")
            return

        print(f"正在处理文件: {test_pdf_path}")
        print(f"使用配置:")
        pprint.pprint(config)

        try:
            strategy = VisionStrategy()
            result = await strategy.process(test_pdf_path, config)
            
            print("\n--- 处理结果 ---")
            if result["success"]:
                print("处理成功！")
                print("\n元数据:")
                pprint.pprint(result["metadata"])
                print(f"\n成功生成 {len(result['content'])} 页图像。")
                # 不打印完整的base64内容，因为它太长了
                if result.get('content'):
                    print("第一页图像内容（部分）:")
                    print(str(result['content'][0])[:200] + "...")
            else:
                print("处理失败。")
                print(f"错误信息: {result['error']}")

        except ImportError as e:
            print(f"依赖库导入失败: {e}")
        except Exception as e:
            print(f"测试过程中发生未知错误: {e}")
        
        print("--------------------")

    # 运行异步主函数
    asyncio.run(main())