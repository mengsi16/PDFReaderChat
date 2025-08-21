"""
PDF处理器 - 统一的PDF处理接口
"""

from typing import Dict, Any, Optional
try:
    from .strategies import (
        ProcessingStrategy,
        DefaultStrategy, 
        PdfPlumberStrategy,
        OCRStrategy,
        VisionStrategy
    )
except ImportError:
    from strategies import (
        ProcessingStrategy,
        DefaultStrategy, 
        PdfPlumberStrategy,
        OCRStrategy,
        VisionStrategy
    )


class PDFProcessor:
    """PDF处理器 - 策略模式实现"""
    
    def __init__(self):
        """初始化PDF处理器"""
        self._strategies: Dict[str, ProcessingStrategy] = {}
        self._register_strategies()
    
    def _register_strategies(self):
        """注册所有可用的处理策略"""
        try:
            self._strategies["default"] = DefaultStrategy()
        except Exception:
            pass
        
        try:
            self._strategies["pdfplumber"] = PdfPlumberStrategy()
        except ImportError:
            pass
        
        try:
            self._strategies["ocr"] = OCRStrategy()
        except ImportError:
            pass
        
        try:
            self._strategies["vision"] = VisionStrategy()
        except ImportError:
            pass
    
    async def process_pdf(self, file_path: str, strategy_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理PDF文件
        
        Args:
            file_path: PDF文件路径
            strategy_config: 策略配置，包含:
                - strategy_name: 策略名称
                - 其他策略特定配置
        
        Returns:
            处理结果
        """
        strategy_name = strategy_config.get("strategy_name", "default")
        
        if strategy_name not in self._strategies:
            return {
                "success": False,
                "error": f"不支持的处理策略: {strategy_name}. 可用策略: {list(self._strategies.keys())}",
                "content": "",
                "metadata": {
                    "file_path": file_path,
                    "strategy": strategy_name
                }
            }
        
        strategy = self._strategies[strategy_name]
        
        # 提取策略特定配置
        strategy_options = {k: v for k, v in strategy_config.items() if k != "strategy_name"}
        
        try:
            result = await strategy.process(file_path, strategy_options)
            return result
        except Exception as e:
            return {
                "success": False,
                "error": f"策略 {strategy_name} 处理失败: {str(e)}",
                "content": "",
                "metadata": {
                    "file_path": file_path,
                    "strategy": strategy_name
                }
            }
    
    def get_available_strategies(self) -> Dict[str, str]:
        """
        获取可用的处理策略
        
        Returns:
            策略名称到描述的映射
        """
        return {
            name: strategy.description 
            for name, strategy in self._strategies.items()
        }
    
    def get_strategy_info(self, strategy_name: str) -> Optional[Dict[str, str]]:
        """
        获取指定策略的信息
        
        Args:
            strategy_name: 策略名称
        
        Returns:
            策略信息或None
        """
        if strategy_name in self._strategies:
            return self._strategies[strategy_name].get_info()
        return None

if __name__ == '__main__':
    import asyncio
    import pprint
    import os

    async def main():
        """交互式测试PDF处理器的主函数"""
        
        processor = PDFProcessor()
        
        # --- 默认测试配置 ---
        default_pdf_path = r"E:\PycharmProject\PDFReader\uploads\5d8f3d0f-c6f2-4252-8cf3-aef159a14a20.pdf"
        # -------------------

        print("--- PDFProcessor 交互式测试 ---")
        
        available_strategies = processor.get_available_strategies()
        if not available_strategies:
            print("错误：没有可用的处理策略。")
            return
            
        strategy_list = list(available_strategies.items())

        while True:
            print("\n" + "="*50)
            print("可用策略:")
            for i, (name, desc) in enumerate(strategy_list):
                print(f"  {i+1}. {name}: {desc}")
            
            # --- 1. 选择策略 ---
            try:
                choice = input(f"\n请输入策略编号或名称进行测试 (或输入 'q' 退出): ").strip()
                if choice.lower() == 'q':
                    print("测试结束。")
                    break

                selected_strategy_name = ""
                if choice.isdigit() and 1 <= int(choice) <= len(strategy_list):
                    selected_strategy_name = strategy_list[int(choice) - 1][0]
                elif choice in available_strategies:
                    selected_strategy_name = choice
                else:
                    print("无效输入，请输入正确的编号或名称。")
                    continue
                
                print(f"\n已选择策略: '{selected_strategy_name}'")

            except (ValueError, IndexError):
                print("无效输入，请输入正确的编号。")
                continue

            # --- 2. 获取文件路径 ---
            user_path = input(f"请输入PDF文件路径 (留空将使用默认路径):\n[{default_pdf_path}] -> ").strip()
            pdf_path = user_path if user_path else default_pdf_path

            if not os.path.exists(pdf_path):
                print(f"\n错误: 文件不存在 -> '{pdf_path}'")
                continue

            # --- 3. 构建策略配置 ---
            strategy_config = {"strategy_name": selected_strategy_name}
            
            # 这里可以为特定策略添加交互式配置，目前使用默认值
            if selected_strategy_name == "ocr":
                strategy_config.update({"dpi": 200, "language": "chi_sim+eng"})
            elif selected_strategy_name == "vision":
                strategy_config.update({"dpi": 150, "max_pages": 5, "image_format": "JPEG"})
            
            print(f"正在使用配置处理文件: {pdf_path}")
            pprint.pprint(strategy_config)

            # --- 4. 执行并打印结果 ---
            try:
                result = await processor.process_pdf(pdf_path, strategy_config)
                
                print("\n--- 处理结果 ---")
                if result.get("success"):
                    print("处理成功！")
                    print("\n元数据:")
                    pprint.pprint(result.get("metadata", {}))
                    
                    content = result.get('content', '')
                    if isinstance(content, str) and content.strip():
                        print(f"\n内容预览 (前500字符):")
                        print(content.strip()[:500].strip() + "\n...")
                    elif isinstance(content, list) and content:
                         print(f"\n内容预览 (第一项):")
                         print(str(content[0])[:500] + "...")
                    else:
                        print("\n警告：未能提取任何内容。")
                else:
                    print("处理失败。")
                    print(f"错误信息: {result.get('error', '未知错误')}")

            except Exception as e:
                print(f"\n测试过程中发生严重错误: {e}")

    # 运行异步主函数
    if __name__ == '__main__':
        asyncio.run(main())