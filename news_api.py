from flask import Flask, jsonify
import time
import requests

app = Flask(__name__)

@app.route('/v1/everyday/one', methods=['GET'])
def get_everyday_news():
    """提供百度热搜新闻API接口"""
    api_url = "https://v.api.aa1.cn/api/topbaidu/"
    
    try:
        # 调用百度热搜API
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()
        
        # 解析API响应
        api_data = response.json()
        
        # 检查响应状态
        if api_data.get('code') != 200:
            return jsonify({
                "code": 500,
                "msg": "API调用失败",
                "timestamp": int(time.time())
            })
        
        # 转换为前端需要的格式
        news_list = api_data.get('newslist', [])
        
        # 构建响应数据
        response_data = {
            "data": [
                {
                    "title": news['title'],
                    "source": "百度热搜",
                    "publish_time": time.strftime("%Y-%m-%d %H:%M", time.localtime()),
                    "url": f"https://www.baidu.com/s?wd={news['title']}",
                    "hotnum": news.get('hotnum', 0)
                }
                for news in news_list[:10]  # 只取前10条新闻
            ],
            "code": 200,
            "msg": "success",
            "timestamp": int(time.time())
        }
        
        return jsonify(response_data)
        
    except requests.exceptions.RequestException as e:
        # 处理网络错误
        return jsonify({
            "code": 500,
            "msg": f"网络错误：{str(e)}",
            "timestamp": int(time.time())
        })
    except Exception as e:
        # 处理其他错误
        return jsonify({
            "code": 500,
            "msg": f"服务器错误：{str(e)}",
            "timestamp": int(time.time())
        })

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8888, debug=True)
