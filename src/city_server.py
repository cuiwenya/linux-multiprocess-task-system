#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
城市服务器模块 - Python 3.9版本
"""
import socket
import threading
import json
import time
import random
import sys
import signal
from typing import Dict, Any, Optional

# 导入配置和工具
from utils import print_colored, create_banner, format_number, simulate_processing, setup_logger
import config

logger = setup_logger("city_server")

class CityServer:
    """城市服务器类"""
    
    def __init__(self, city_data: Dict, port: int):
        self.city_data = city_data
        self.port = port
        self.host = config.NETWORK_CONFIG["host"]
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.request_count = 0
        
    def start(self) -> None:
        """启动城市服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.running = True
            
            # 显示启动信息
            banner = create_banner(f"城市服务器: {self.city_data['name']}")
            print_colored(banner, "cyan", "bold")
            
            print_colored(f"📍 城市: {self.city_data['name']}", "green")
            print_colored(f"📡 地址: {self.host}:{self.port}", "blue")
            print_colored(f"👥 人口: {format_number(self.city_data['population'])}", "yellow")
            print_colored(f"🌍 面积: {self.city_data['area']} km²", "yellow")
            print_colored(f"🌤️  气候: {self.city_data['climate']}", "yellow")
            print_colored(f"🏷️  特色: {self.city_data['specialty']}", "yellow")
            
            logger.info(f"城市服务器 {self.city_data['name']} 启动成功，监听 {self.host}:{self.port}")
            
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    
                    # 在新线程中处理请求
                    thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, address)
                    )
                    thread.daemon = True
                    thread.start()
                    
                except KeyboardInterrupt:
                    print_colored(f"🛑 {self.city_data['name']} 收到停止信号", "yellow")
                    break
                except Exception as e:
                    if self.running:
                        logger.error(f"接受连接时出错: {e}")
                        
        except Exception as e:
            logger.error(f"启动城市服务器失败: {e}")
            
        finally:
            self.stop()
    
    def handle_client(self, client_socket: socket.socket, address: tuple) -> None:
        """处理客户端连接"""
        try:
            client_socket.settimeout(config.NETWORK_CONFIG["timeout"]["city_visit"])
            
            # 接收请求
            request_data = client_socket.recv(1024)
            if not request_data:
                return
            
            self.request_count += 1
            request_id = self.request_count
            
            # 解析请求
            try:
                request = json.loads(request_data.decode('utf-8'))
                traveler_id = request.get('traveler_id', 'unknown')
                
                logger.info(f"收到请求 #{request_id} 来自 {traveler_id} @ {address}")
                
                # 模拟处理时间
                processing_time = simulate_processing(
                    config.MISSION_CONFIG["min_processing_time"],
                    config.MISSION_CONFIG["max_processing_time"]
                )
                
                # 准备响应数据
                response = {
                    "status": "success",
                    "request_id": request_id,
                    "city": self.city_data['name'],
                    "port": self.port,
                    "data": self.city_data,
                    "timestamp": time.time(),
                    "processing_time": processing_time,
                    "message": f"欢迎来到{self.city_data['name']}！{self.city_data['description']}"
                }
                
                # 发送响应
                response_json = json.dumps(response, ensure_ascii=False)
                client_socket.send(response_json.encode('utf-8'))
                
                logger.info(f"已响应请求 #{request_id}，处理时间: {processing_time}秒")
                
            except json.JSONDecodeError:
                logger.error(f"无效的JSON请求来自 {address}")
                error_response = {
                    "status": "error",
                    "message": "无效的请求格式"
                }
                client_socket.send(json.dumps(error_response).encode('utf-8'))
                
        except socket.timeout:
            logger.warning(f"处理请求超时 (地址: {address})")
        except Exception as e:
            logger.error(f"处理客户端请求时出错: {e}")
            
        finally:
            client_socket.close()
    
    def stop(self) -> None:
        """停止服务器"""
        if not self.running:
            return
            
        self.running = False
        
        if self.server_socket:
            try:
                # 创建临时连接以打破accept阻塞
                temp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                temp_socket.settimeout(1)
                temp_socket.connect((self.host, self.port))
                temp_socket.close()
            except:
                pass
            
            self.server_socket.close()
        
        logger.info(f"城市服务器 {self.city_data['name']} 已停止")
        logger.info(f"总处理请求数: {self.request_count}")

def start_single_city(city_data: Dict, port: int) -> None:
    """启动单个城市服务器"""
    server = CityServer(city_data, port)
    server.start()

if __name__ == "__main__":
    # 命令行接口
    import argparse
    
    parser = argparse.ArgumentParser(description="城市服务器 - Python 3.9版本")
    parser.add_argument("--city", type=str, required=True, help="城市名称")
    parser.add_argument("--port", type=int, required=True, help="服务器端口")
    parser.add_argument("--log", type=str, default="../logs/city_server.log", help="日志文件路径")
    
    args = parser.parse_args()
    
    # 设置日志
    logger = setup_logger("city_server", args.log)
    
    # 查找城市数据
    city_info = None
    for city in config.CITIES:
        if city["name"] == args.city:
            city_info = city
            break
    
    if city_info:
        start_single_city(city_info, args.port)
    else:
        logger.error(f"未找到城市 '{args.city}' 的配置")
        print(f"可用城市: {', '.join([c['name'] for c in config.CITIES])}")
        sys.exit(1)
