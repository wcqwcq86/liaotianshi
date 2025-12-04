import logging
from database import init_database, get_db

# 配置日志
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_database():
    """测试数据库功能"""
    logger.info("开始测试数据库功能...")
    
    try:
        # 初始化数据库
        db = init_database()
        logger.info("数据库初始化成功")
        
        # 测试添加用户
        logger.info("测试添加用户...")
        user_id1 = db.add_user("测试用户1")
        user_id2 = db.add_user("测试用户2")
        logger.info(f"添加用户成功: user_id1={user_id1}, user_id2={user_id2}")
        
        # 测试保存消息
        logger.info("测试保存消息...")
        msg_id1 = db.save_message(user_id1, "测试用户1", "你好，这是第一条测试消息")
        msg_id2 = db.save_message(user_id2, "测试用户2", "你好，这是第二条测试消息")
        msg_id3 = db.save_message(user_id1, "测试用户1", "@测试用户2 这是一条@消息")
        logger.info(f"保存消息成功: msg_id1={msg_id1}, msg_id2={msg_id2}, msg_id3={msg_id3}")
        
        # 测试保存事件
        logger.info("测试保存事件...")
        event_id1 = db.save_event('user_joined', user_id1, "测试用户1")
        event_id2 = db.save_event('user_left', user_id2, "测试用户2")
        logger.info(f"保存事件成功: event_id1={event_id1}, event_id2={event_id2}")
        
        # 测试获取历史消息
        logger.info("测试获取历史消息...")
        messages = db.get_messages()
        logger.info(f"获取到 {len(messages)} 条历史消息")
        for i, msg in enumerate(messages, 1):
            logger.info(f"消息 {i}: {msg['nickname']} - {msg['content']} ({msg['created_at']})")
        
        # 测试获取历史事件
        logger.info("测试获取历史事件...")
        events = db.get_events()
        logger.info(f"获取到 {len(events)} 条历史事件")
        for i, event in enumerate(events, 1):
            logger.info(f"事件 {i}: {event['event_type']} - {event['nickname']} ({event['created_at']})")
        
        # 测试获取组合历史记录
        logger.info("测试获取组合历史记录...")
        combined = db.get_combined_history()
        logger.info(f"获取到 {len(combined)} 条组合历史记录")
        for i, item in enumerate(combined, 1):
            if item['record_type'] == 'message':
                logger.info(f"记录 {i} [消息]: {item['nickname']} - {item['content']}")
            else:
                logger.info(f"记录 {i} [事件]: {item['event_type']} - {item['nickname']}")
        
        logger.info("数据库功能测试完成，所有测试通过！")
        return True
        
    except Exception as e:
        logger.error(f"数据库测试失败: {e}")
        return False
    finally:
        # 关闭数据库连接
        if 'db' in locals():
            db.close()

if __name__ == "__main__":
    test_database()
