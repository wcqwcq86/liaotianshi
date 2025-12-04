import asyncio
import json
import logging
import requests
from datetime import datetime
import websockets
from database import init_database, get_db

# 配置日志
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 初始化数据库
db = init_database()

# 存储活跃的WebSocket连接
connected_users = {}
# 存储在线用户昵称
online_users = set()
# 存储用户ID和昵称的映射
user_info = {}  # websocket -> {user_id, nickname}

async def handle_client(websocket, path=None):
    """处理每个WebSocket客户端连接"""
    user_nickname = None
    user_id = None
    
    try:
        # 等待用户登录消息
        async for message in websocket:
            try:
                data = json.loads(message)
                
                # 处理注册消息
                if data.get('type') == 'register':
                    username = data.get('username')
                    password = data.get('password')
                    nickname = data.get('nickname')
                    
                    if not username or not password or not nickname:
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': '用户名、密码和昵称不能为空'
                        }))
                        continue
                    
                    # 检查用户名和昵称格式
                    if len(username) < 3 or len(username) > 20:
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': '用户名长度应为3-20个字符'
                        }))
                        continue
                    
                    if len(password) < 6 or len(password) > 20:
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': '密码长度应为6-20个字符'
                        }))
                        continue
                    
                    if len(nickname) < 2 or len(nickname) > 20:
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': '昵称长度应为2-20个字符'
                        }))
                        continue
                    
                    # 检查昵称是否已被在线用户使用
                    if nickname in online_users:
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': '该昵称已被使用，请更换昵称'
                        }))
                        continue
                    
                    # 注册新用户
                    success, message = db.register_user(username, password, nickname)
                    if success:
                        await websocket.send(json.dumps({
                            'type': 'register_success',
                            'message': '注册成功，请使用新账号登录'
                        }))
                    else:
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': message
                        }))
                
                # 处理登录消息
                elif data.get('type') == 'login' or data.get('type') == 'join':
                    username = data.get('username')
                    password = data.get('password')
                    
                    # 支持旧版基于昵称的登录（兼容性处理）
                    if not username or not password:
                        user_nickname = data.get('nickname')
                        if not user_nickname:
                            await websocket.send(json.dumps({
                                'type': 'error',
                                'message': '用户名和密码不能为空'
                            }))
                            continue
                        
                        # 检查昵称唯一性
                        if user_nickname in online_users:
                            await websocket.send(json.dumps({
                                'type': 'error',
                                'message': '该昵称已被使用，请更换昵称'
                            }))
                            continue
                        
                        # 为旧版用户创建默认账号（用户名=昵称，密码=123456）
                        success, message = db.register_user(user_nickname, '123456', user_nickname)
                        if not success and '用户名已存在' in message:
                            # 尝试使用默认密码登录
                            success, user_id, user_nickname = db.authenticate_user(user_nickname, '123456')
                            if not success:
                                await websocket.send(json.dumps({
                                    'type': 'error',
                                    'message': '登录失败，请检查用户名和密码'
                                }))
                                continue
                        elif success:
                            # 新用户注册成功
                            success, user_id, user_nickname = db.authenticate_user(user_nickname, '123456')
                        else:
                            await websocket.send(json.dumps({
                                'type': 'error',
                                'message': message
                            }))
                            continue
                    else:
                        # 新版用户名/密码认证
                        success, user_id, user_nickname = db.authenticate_user(username, password)
                        if not success:
                            await websocket.send(json.dumps({
                                'type': 'error',
                                'message': '用户名或密码错误'
                            }))
                            continue
                        
                        # 检查昵称是否已被在线用户使用（防止同一个账号在多个地方登录）
                        if user_nickname in online_users:
                            await websocket.send(json.dumps({
                                'type': 'error',
                                'message': '该账号已在其他地方登录'
                            }))
                            continue
                    
                    # 注册用户
                    connected_users[websocket] = user_nickname
                    online_users.add(user_nickname)
                    user_info[websocket] = {'user_id': user_id, 'nickname': user_nickname}
                    
                    logger.info(f"用户 {user_nickname} 已登录")
                    
                    # 保存用户加入事件到数据库
                    db.save_event('user_joined', user_id=user_id, nickname=user_nickname)
                    
                    # 发送登录成功消息给当前用户
                    await websocket.send(json.dumps({
                        'type': 'login_success',
                        'nickname': user_nickname,
                        'users': list(online_users)
                    }))
                    
                    # 广播用户加入消息给其他用户
                    broadcast_message = {
                        'type': 'user_joined',
                        'nickname': user_nickname,
                        'message': f"{user_nickname} 加入了聊天室",
                        'users': list(online_users),
                        'timestamp': datetime.now().isoformat()
                    }
                    await broadcast(broadcast_message, exclude=[websocket])
                    
                # 处理聊天消息
                elif (data.get('type') == 'message' or 'content' in data) and user_nickname:
                    logger.info(f"收到聊天消息: {json.dumps(data, ensure_ascii=False, default=str)}")
                    content = data.get('content', '') or data.get('message', '')
                    content = content.strip()
                    logger.info(f"解析后的消息内容: '{content}'")
                    
                    if not content:
                        logger.info("消息内容为空，忽略")
                        continue
                    
                    # 检查是否包含@指令
                    metadata = {}
                    if content.startswith('@'):
                        logger.info("检测到@指令")
                        parts = content.split(' ', 1)
                        logger.info(f"解析指令部分: {parts}")
                        command = parts[0].lower()
                        logger.info(f"解析出的指令: '{command}'")
                        
                        # 处理不需要参数的@指令（如@音乐、@新闻）
                        if len(parts) == 1:
                            metadata['command'] = command
                            metadata['command_content'] = ''
                            
                            # 处理@音乐指令
                            if command == '@音乐':
                                logger.info("收到@音乐指令")
                                
                                # 调用音乐API
                                music_api = "https://v2.xxapi.cn/api/randomkuwo"
                                logger.info(f"开始调用音乐API: {music_api}")
                                try:
                                    response = requests.get(music_api, timeout=10)
                                    logger.info(f"音乐API响应状态码: {response.status_code}")
                                    logger.info(f"音乐API响应内容: {response.text}")
                                    response.raise_for_status()  # 检查HTTP错误
                                    
                                    music_data = response.json()
                                    logger.info(f"音乐API JSON响应: {json.dumps(music_data, ensure_ascii=False, default=str)}")
                                    
                                    # 检查响应结构
                                    if not isinstance(music_data, dict):
                                        logger.error(f"音乐API返回了非JSON对象: {music_data}")
                                        error_msg = {
                                            'type': 'message',
                                            'username': '系统',
                                            'message': "音乐API返回格式错误",
                                            'timestamp': datetime.now().isoformat()
                                        }
                                        await broadcast(error_msg)
                                    elif music_data.get('code') == 200:
                                        # 解析音乐数据
                                        music_info = music_data.get('data', {})
                                        logger.info(f"解析音乐数据: {json.dumps(music_info, ensure_ascii=False, default=str)}")
                                        
                                        if not isinstance(music_info, dict):
                                            logger.error(f"音乐API的data字段不是对象: {music_info}")
                                            error_msg = {
                                                'type': 'message',
                                                'username': '系统',
                                                'message': "音乐API返回数据格式错误",
                                                'timestamp': datetime.now().isoformat()
                                            }
                                            await broadcast(error_msg)
                                        else:
                                            if music_info:
                                                # 构建音乐消息对象
                                                music_message = {
                                                    'type': 'music_card',
                                                    'username': user_nickname,
                                                    'music_info': {
                                                        'name': music_info.get('name', '未知歌曲'),
                                                        'singer': music_info.get('singer', '未知歌手'),
                                                        'image': music_info.get('image', ''),
                                                        'url': music_info.get('url', '')
                                                    },
                                                    'timestamp': datetime.now().isoformat()
                                                }
                                                
                                                logger.info(f"构建音乐消息: {json.dumps(music_message, ensure_ascii=False, default=str)}")
                                                
                                                # 广播音乐卡片给所有用户
                                                await broadcast(music_message)
                                                logger.info(f"已广播音乐卡片消息")
                                                
                                                # 保存音乐消息到数据库
                                                try:
                                                    db.save_message(user_id, user_nickname, content, 'music_card', {
                                                        'command': '@音乐',
                                                        'music_info': music_info
                                                    })
                                                    logger.info(f"已保存音乐消息到数据库")
                                                except Exception as db_error:
                                                    logger.error(f"保存音乐消息到数据库出错: {db_error}")
                                    else:
                                        logger.error(f"音乐API返回错误: {music_data.get('msg', '未知错误')}")
                                        error_msg = {
                                            'type': 'message',
                                            'username': '系统',
                                            'message': f"获取音乐信息失败: {music_data.get('msg', '未知错误')}",
                                            'timestamp': datetime.now().isoformat()
                                        }
                                        await broadcast(error_msg)
                                except requests.exceptions.RequestException as e:
                                    logger.error(f"调用音乐API网络错误: {e}")
                                    error_msg = {
                                        'type': 'message',
                                        'username': '系统',
                                        'message': f"网络错误，无法获取音乐: {str(e)}",
                                        'timestamp': datetime.now().isoformat()
                                    }
                                    await broadcast(error_msg)
                                except json.JSONDecodeError as e:
                                    logger.error(f"解析音乐API响应JSON出错: {e}")
                                    logger.error(f"响应内容: {response.text}")
                                    error_msg = {
                                        'type': 'message',
                                        'username': '系统',
                                        'message': "解析音乐数据失败",
                                        'timestamp': datetime.now().isoformat()
                                    }
                                    await broadcast(error_msg)
                                except Exception as e:
                                    logger.error(f"处理@音乐指令出错: {e}", exc_info=True)
                                    error_msg = {
                                        'type': 'message',
                                        'username': '系统',
                                        'message': f"获取音乐时发生未知错误: {str(e)}",
                                        'timestamp': datetime.now().isoformat()
                                    }
                                    await broadcast(error_msg)
                            # 处理@新闻指令
                            elif command == '@新闻':
                                logger.info("收到@新闻指令")
                                
                                # 调用新闻API
                                news_api = "http://127.0.0.1:8888/v1/everyday/one"
                                logger.info(f"开始调用新闻API: {news_api}")
                                try:
                                    response = requests.get(news_api, timeout=10)
                                    logger.info(f"新闻API响应状态码: {response.status_code}")
                                    logger.info(f"新闻API响应内容: {response.text}")
                                    response.raise_for_status()  # 检查HTTP错误
                                    
                                    news_data = response.json()
                                    logger.info(f"新闻API JSON响应: {json.dumps(news_data, ensure_ascii=False, default=str)}")
                                    
                                    # 检查响应结构
                                    if not isinstance(news_data, dict):
                                        logger.error(f"新闻API返回了非JSON对象: {news_data}")
                                        error_msg = {
                                            'type': 'message',
                                            'username': '系统',
                                            'message': "新闻API返回格式错误",
                                            'timestamp': datetime.now().isoformat()
                                        }
                                        await broadcast(error_msg)
                                    else:
                                        # 构建新闻消息对象
                                        # 将单个新闻对象包装成数组，以便前端统一处理
                                        if news_data.get('code') == 200 and 'data' in news_data:
                                            # 如果data是单个对象，将其包装成数组
                                            if isinstance(news_data['data'], dict):
                                                news_data['data'] = [news_data['data']]
                                        
                                        news_message = {
                                            'type': 'news_list',
                                            'username': user_nickname,
                                            'news_data': news_data,
                                            'timestamp': datetime.now().isoformat()
                                        }
                                        
                                        logger.info(f"构建新闻消息: {json.dumps(news_message, ensure_ascii=False, default=str)}")
                                        
                                        # 广播新闻列表给所有用户
                                        await broadcast(news_message)
                                        logger.info(f"已广播新闻列表消息")
                                        
                                        # 保存新闻消息到数据库
                                        try:
                                            db.save_message(user_id, user_nickname, content, 'news_list', {
                                                'command': '@新闻',
                                                'news_data': news_data
                                            })
                                            logger.info(f"已保存新闻消息到数据库")
                                        except Exception as db_error:
                                            logger.error(f"保存新闻消息到数据库出错: {db_error}")
                                except requests.exceptions.RequestException as e:
                                    logger.error(f"调用新闻API网络错误: {e}")
                                    error_msg = {
                                        'type': 'message',
                                        'username': '系统',
                                        'message': f"网络错误，无法获取新闻: {str(e)}",
                                        'timestamp': datetime.now().isoformat()
                                    }
                                    await broadcast(error_msg)
                                except json.JSONDecodeError as e:
                                    logger.error(f"解析新闻API响应JSON出错: {e}")
                                    logger.error(f"响应内容: {response.text}")
                                    error_msg = {
                                        'type': 'message',
                                        'username': '系统',
                                        'message': "解析新闻数据失败",
                                        'timestamp': datetime.now().isoformat()
                                    }
                                    await broadcast(error_msg)
                                except Exception as e:
                                    logger.error(f"处理@新闻指令出错: {e}", exc_info=True)
                                    error_msg = {
                                        'type': 'message',
                                        'username': '系统',
                                        'message': f"获取新闻时发生未知错误: {str(e)}",
                                        'timestamp': datetime.now().isoformat()
                                    }
                                    await broadcast(error_msg)
                        
                        # 处理需要参数的@指令（如@天气）
                        elif len(parts) >= 2:
                            metadata['command'] = command
                            metadata['command_content'] = parts[1]
                            
                            # 处理@天气指令
                            if command == '@天气':
                                if len(parts) < 2 or not parts[1].strip():
                                    # 没有提供地点参数
                                    error_msg = {"type": "error", "message": "请提供地点参数，格式: @天气 北京"}
                                    await websocket.send(json.dumps(error_msg))
                                    continue
                                
                                location = parts[1].strip()
                                logger.info(f"收到@天气指令: 地点: {location}")
                                
                                # WMO天气代码映射
                                weather_code_map = {
                                    0: {'type': 'clear', 'description': '晴朗无云'},
                                    1: {'type': 'clear', 'description': '晴间多云'},
                                    2: {'type': 'partly_cloudy', 'description': '多云'},
                                    3: {'type': 'cloudy', 'description': '阴'},
                                    45: {'type': 'fog', 'description': '雾'},
                                    48: {'type': 'fog', 'description': '霾'},
                                    51: {'type': 'drizzle', 'description': '毛毛雨'},
                                    53: {'type': 'drizzle', 'description': '小到中雨'},
                                    55: {'type': 'drizzle', 'description': '大雨'},
                                    61: {'type': 'rain', 'description': '小雨'},
                                    63: {'type': 'rain', 'description': '中雨'},
                                    65: {'type': 'rain', 'description': '大雨'},
                                    71: {'type': 'snow', 'description': '小雪'},
                                    73: {'type': 'snow', 'description': '中雪'},
                                    75: {'type': 'snow', 'description': '大雪'},
                                    80: {'type': 'rain', 'description': '阵雨'},
                                    81: {'type': 'rain', 'description': '小到中阵雨'},
                                    82: {'type': 'rain', 'description': '大阵雨'},
                                    95: {'type': 'thunderstorm', 'description': '雷暴'},
                                    96: {'type': 'thunderstorm', 'description': '雷暴伴冰雹'},
                                    99: {'type': 'thunderstorm', 'description': '雷暴伴大冰雹'}
                                }
                                
                                # 调用天气API（使用不需要API密钥的免费接口）
                                # 使用Open-Meteo的天气API，通过城市名查询坐标
                                try:
                                    logger.info(f"开始天气API调用: 地点={location}")
                                    
                                    # 1. 先通过城市名获取坐标
                                    geocoding_api = f"https://geocoding-api.open-meteo.com/v1/search?name={location}&count=1&language=zh&format=json"
                                    logger.info(f"调用地理编码API: {geocoding_api}")
                                    geocoding_response = requests.get(geocoding_api, timeout=10)
                                    logger.info(f"地理编码API响应状态: {geocoding_response.status_code}")
                                    geocoding_data = geocoding_response.json()
                                    logger.info(f"地理编码API响应数据: {geocoding_data}")
                                    
                                    if geocoding_data.get('results'):
                                        # 获取第一个结果的坐标
                                        location_info = geocoding_data['results'][0]
                                        lat = location_info.get('latitude')
                                        lon = location_info.get('longitude')
                                        city_name = location_info.get('name')
                                        country = location_info.get('country')
                                        
                                        logger.info(f"获取到坐标: {lat}, {lon} (城市: {city_name}, {country})")
                                        
                                        if lat is not None and lon is not None:
                                            # 2. 使用坐标获取天气数据
                                            weather_api = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true&timezone=Asia/Shanghai"
                                            logger.info(f"调用天气API: {weather_api}")
                                            weather_response = requests.get(weather_api, timeout=10)
                                            logger.info(f"天气API响应状态: {weather_response.status_code}")
                                            weather_data = weather_response.json()
                                            logger.info(f"天气API响应数据: {weather_data}")
                                            
                                            if weather_data.get('current_weather'):
                                                current = weather_data['current_weather']
                                                weather_code = current.get('weathercode', 0)
                                                weather_info = weather_code_map.get(weather_code, {'type': 'unknown', 'description': '未知天气'})
                                                weather_msg = f"{city_name}, {country}的天气情况：\n"
                                                weather_msg += f"天气：{weather_info['description']}\n"
                                                weather_msg += f"温度：{current.get('temperature', '未知')}°C\n"
                                                weather_msg += f"风力：{current.get('windspeed', '未知')} km/h\n"
                                                weather_msg += f"风向：{current.get('winddirection', '未知')}°\n"
                                                weather_msg += f"更新时间：{current.get('time', '未知')}"
                                                
                                                logger.info(f"天气信息: {weather_msg}")
                                                logger.info(f"天气类型: {weather_info['type']}")
                                                
                                                # 构建天气消息对象
                                                weather_message = {
                                                    'type': 'weather',
                                                    'username': '系统',
                                                    'message': weather_msg,
                                                    'timestamp': datetime.now().isoformat(),
                                                    'weather_type': weather_info['type'],
                                                    'weather_code': weather_code,
                                                    'temperature': current.get('temperature'),
                                                    'location': f"{city_name}, {country}"
                                                }
                                                           
                                                logger.info(f"构建天气消息: {weather_message}")
                                                
                                                # 广播天气信息给所有用户
                                                await broadcast(weather_message)
                                                           
                                                # 保存系统天气消息到数据库
                                                db.save_message(0, '系统', weather_msg, 'system_message', {
                                                    'command': '@天气',
                                                    'location': location,
                                                    'weather_data': current
                                                })
                                                
                                                logger.info(f"天气消息已广播")
                                            else:
                                                # 无法获取天气数据
                                                logger.error(f"无法获取天气数据：{lat}, {lon}")
                                                error_msg = {
                                                    'type': 'message',
                                                    'username': '系统',
                                                    'message': f"无法获取'{location}'的天气信息",
                                                    'timestamp': datetime.now().isoformat()
                                                }
                                                await broadcast(error_msg)
                                        else:
                                            # 坐标无效
                                            logger.error(f"无法获取有效的坐标：{location}")
                                            error_msg = {
                                                'type': 'message',
                                                'username': '系统',
                                                'message': f"无法获取'{location}'的有效坐标",
                                                'timestamp': datetime.now().isoformat()
                                            }
                                            await broadcast(error_msg)
                                    else:
                                        # 未找到该地点
                                        logger.error(f"未找到地点：{location}")
                                        error_msg = {
                                            'type': 'message',
                                            'username': '系统',
                                            'message': f"未找到地点'{location}'，请检查地点名称是否正确",
                                            'timestamp': datetime.now().isoformat()
                                        }
                                        await broadcast(error_msg)
                                except Exception as e:
                                    logger.error(f"处理@天气指令出错: {e}", exc_info=True)
                                    error_msg = {
                                        'type': 'message',
                                        'username': '系统',
                                        'message': f"获取天气信息时发生错误: {str(e)}",
                                        'timestamp': datetime.now().isoformat()
                                    }
                                    await broadcast(error_msg)
                        
                        # 其他@指令处理
                        elif command in ['@电影', '@小科比']:
                            logger.info(f"收到@指令: {command} 内容: {parts[1]}")
                            # 可以在这里添加AI回复逻辑
                    
                    # 保存消息到数据库
                    message_metadata = {
                        'has_command': content.startswith('@'),
                        'command_info': metadata if content.startswith('@') else {}
                    }
                    db.save_message(user_id, user_nickname, content, 'message', message_metadata)
                    
                    # 构建消息对象
                    chat_message = {
                        'type': 'message',
                        'username': user_nickname,
                        'message': content,
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    # 广播消息给所有用户
                    await broadcast(chat_message)
                    
                # 处理获取历史记录请求
                elif data.get('type') == 'get_history':
                    try:
                        limit = data.get('limit', 100)
                        history = db.get_combined_history(limit=limit)
                        
                        # 格式化历史记录响应
                        history_response = []
                        for item in history:
                            if item['record_type'] == 'message':
                                history_response.append({
                                    'type': 'message',
                                    'username': item['nickname'],
                                    'message': item['content'],
                                    'timestamp': item['created_at']
                                })
                            elif item['record_type'] == 'event':
                                if item['event_type'] == 'user_joined':
                                    history_response.append({
                                        'type': 'user_joined',
                                        'nickname': item['nickname'],
                                        'message': f"{item['nickname']} 加入了聊天室",
                                        'timestamp': item['created_at']
                                    })
                                elif item['event_type'] == 'user_left' and item['nickname']:
                                    history_response.append({
                                        'type': 'user_left',
                                        'nickname': item['nickname'],
                                        'message': f"{item['nickname']} 离开了聊天室",
                                        'timestamp': item['created_at']
                                    })
                        
                        await websocket.send(json.dumps({
                            'type': 'history_response',
                            'history': history_response
                        }))
                        
                    except Exception as e:
                        logger.error(f"获取历史记录失败: {e}")
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': '获取历史记录失败'
                        }))
            
            except json.JSONDecodeError:
                await websocket.send(json.dumps({
                    'type': 'error',
                    'message': '无效的消息格式'
                }))
            except Exception as e:
                logger.error(f"处理消息时出错: {e}")
                await websocket.send(json.dumps({
                    'type': 'error',
                    'message': '处理消息时出错'
                }))
    
    except websockets.exceptions.ConnectionClosedError:
        logger.info(f"连接意外关闭: {user_nickname}")
    except Exception as e:
        logger.error(f"客户端处理异常: {e}")
    finally:
        # 清理用户连接
        if websocket in connected_users:
            user_nickname = connected_users[websocket]
            # 获取用户ID
            user_id = None
            if websocket in user_info:
                user_id = user_info[websocket]['user_id']
                del user_info[websocket]
            
            del connected_users[websocket]
            online_users.discard(user_nickname)
            logger.info(f"用户 {user_nickname} 已退出")
            
            # 保存用户离开事件到数据库
            db.save_event('user_left', user_id=user_id, nickname=user_nickname)
            
            # 广播用户离开消息
            leave_message = {
                'type': 'user_left',
                'nickname': user_nickname,
                'message': f"{user_nickname} 离开了聊天室",
                'users': list(online_users),
                'timestamp': datetime.now().isoformat()
            }
            await broadcast(leave_message)

async def broadcast(message, exclude=None):
    """广播消息给所有连接的用户，可选排除某些连接"""
    if exclude is None:
        exclude = []
    
    # 将消息转换为JSON字符串
    message_str = json.dumps(message)
    
    # 复制连接列表以避免在迭代过程中修改
    connections = list(connected_users.keys())
    
    # 并发发送消息
    tasks = []
    for conn in connections:
        if conn not in exclude:
            tasks.append(send_message(conn, message_str))
    
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)

async def send_message(websocket, message):
    """发送消息给单个WebSocket连接"""
    try:
        await websocket.send(message)
    except Exception as e:
        logger.error(f"发送消息失败: {e}")
        # 如果发送失败，清理连接
        if websocket in connected_users:
            user_nickname = connected_users[websocket]
            del connected_users[websocket]
            online_users.discard(user_nickname)
            logger.info(f"发送失败，移除用户 {user_nickname}")

async def main():
    """主函数，启动WebSocket服务器"""
    # 创建WebSocket服务器
    server = await websockets.serve(
        handle_client,
        "0.0.0.0",  # 监听所有网络接口
        8001,        # 端口
        ping_interval=30,  # 心跳间隔
        ping_timeout=60    # 心跳超时
    )
    
    logger.info("WebSocket服务器已启动，监听端口 8001")
    
    # 运行服务器直到被中断
    async with server:
        await server.serve_forever()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("WebSocket服务器已关闭")
    except Exception as e:
        logger.error(f"服务器启动失败: {e}")
    finally:
        # 关闭数据库连接
        if db:
            db.close()
            logger.info("数据库连接已关闭")