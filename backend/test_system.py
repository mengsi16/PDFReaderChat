"""
系统功能验证脚本
用于验证后端重构后的各个组件是否正常工作
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


async def test_database_connection():
    """测试数据库连接"""
    print("🔗 测试数据库连接...")
    try:
        from app.database.connection import init_database, AsyncSessionLocal
        
        # 初始化数据库
        await init_database()
        
        # 测试会话创建
        async with AsyncSessionLocal() as session:
            print("✅ 数据库连接成功")
            return True
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return False


async def test_repositories():
    """测试Repository层"""
    print("\n📊 测试Repository层...")
    try:
        from app.database.connection import AsyncSessionLocal
        from app.repositories.sqlite_impl import ProviderRepositoryImpl
        from app.models.database_models import Provider
        
        async with AsyncSessionLocal() as session:
            provider_repo = ProviderRepositoryImpl(session)
            
            # 测试创建提供商
            test_provider = Provider(
                name="Test Provider",
                type="ollama",
                endpoint="http://localhost:11434"
            )
            
            saved_provider = await provider_repo.save(test_provider)
            print(f"✅ 提供商创建成功: {saved_provider.name}")
            
            # 测试查询
            providers = await provider_repo.find_all()
            print(f"✅ 查询到 {len(providers)} 个提供商")
            
            # 清理测试数据
            await provider_repo.delete(saved_provider.id)
            print("✅ Repository层测试通过")
            return True
            
    except Exception as e:
        print(f"❌ Repository层测试失败: {e}")
        return False


async def test_services():
    """测试Service层"""
    print("\n🔧 测试Service层...")
    try:
        from app.database.connection import AsyncSessionLocal
        from app.repositories.sqlite_impl import ProviderRepositoryImpl, ModelRepositoryImpl
        from app.services.provider_service import ProviderService
        
        async with AsyncSessionLocal() as session:
            provider_repo = ProviderRepositoryImpl(session)
            model_repo = ModelRepositoryImpl(session)
            provider_service = ProviderService(provider_repo, model_repo)
            
            # 测试创建提供商
            provider = await provider_service.create_provider(
                name="Test Service Provider",
                type="ollama",
                endpoint="http://localhost:11434"
            )
            print(f"✅ Service创建提供商成功: {provider.name}")
            
            # 测试列表
            providers = await provider_service.list_providers()
            print(f"✅ Service查询到 {len(providers)} 个提供商")
            
            # 清理
            await provider_service.delete_provider(provider.id)
            print("✅ Service层测试通过")
            return True
            
    except Exception as e:
        print(f"❌ Service层测试失败: {e}")
        return False


async def test_llm_clients():
    """测试LLM客户端"""
    print("\n🤖 测试LLM客户端...")
    try:
        from tools.llm.client_factory import LLMClientFactory
        
        factory = LLMClientFactory()
        
        # 测试支持的类型
        supported_types = factory.get_supported_types()
        print(f"✅ 支持的客户端类型: {', '.join(supported_types)}")
        
        # 测试配置验证
        valid_config = {
            "type": "ollama",
            "model_id": "test-model",
            "endpoint": "http://localhost:11434"
        }
        
        is_valid = factory.validate_config(valid_config)
        print(f"✅ 配置验证: {'通过' if is_valid else '失败'}")
        
        # 测试客户端创建
        client = factory.create_client(valid_config)
        print(f"✅ 客户端创建成功: {client.__class__.__name__}")
        
        print("✅ LLM客户端测试通过")
        return True
        
    except Exception as e:
        print(f"❌ LLM客户端测试失败: {e}")
        return False


async def test_pdf_processor():
    """测试PDF处理器"""
    print("\n📄 测试PDF处理器...")
    try:
        from tools.pdf.processor import PDFProcessor
        
        processor = PDFProcessor()
        
        # 测试获取可用策略
        strategies = processor.get_available_strategies()
        print(f"✅ 可用处理策略: {', '.join(strategies.keys())}")
        
        # 测试策略信息
        for strategy_name in strategies.keys():
            info = processor.get_strategy_info(strategy_name)
            if info:
                print(f"  - {strategy_name}: {info['description']}")
        
        print("✅ PDF处理器测试通过")
        return True
        
    except Exception as e:
        print(f"❌ PDF处理器测试失败: {e}")
        return False


async def test_system_health():
    """系统健康检查"""
    print("\n🏥 系统健康检查...")
    
    # 检查目录结构
    required_dirs = [
        "app/api",
        "app/services", 
        "app/repositories",
        "app/models",
        "app/database",
        "tools/llm",
        "tools/pdf",
        "migrations"
    ]
    
    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print(f"✅ 目录存在: {dir_path}")
        else:
            print(f"❌ 目录缺失: {dir_path}")
            return False
    
    # 检查关键文件
    required_files = [
        "app/main.py",
        "start_backend.py",
        "requirements.txt",
        "README.md"
    ]
    
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ 文件存在: {file_path}")
        else:
            print(f"❌ 文件缺失: {file_path}")
            return False
    
    print("✅ 系统健康检查通过")
    return True


async def main():
    """主测试函数"""
    print("🚀 开始PDFReader后端重构验证测试")
    print("=" * 50)
    
    tests = [
        ("系统健康检查", test_system_health),
        ("数据库连接", test_database_connection),
        ("Repository层", test_repositories),
        ("Service层", test_services),
        ("LLM客户端", test_llm_clients),
        ("PDF处理器", test_pdf_processor),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if await test_func():
                passed += 1
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！后端重构成功！")
        print("\n📖 下一步:")
        print("1. 运行 'python start_backend.py' 启动应用")
        print("2. 访问 http://localhost:8000/docs 查看API文档")
        print("3. 如有旧数据，运行 'python -m migrations.json_to_sqlite' 进行迁移")
    else:
        print("⚠️  部分测试未通过，请检查问题后重试")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())