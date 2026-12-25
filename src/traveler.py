#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
旅行家模块 - Python 3.9版本
"""
import socket
import json
import time
import random
import sys
from typing import List, Dict, Any, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

# 导入配置和工具
from utils import print_colored, create_banner, format_number, setup_logger, ProgressBar, socket_context
import config

logger = setup_logger("traveler")

class Traveler:
    """旅行家类"""
    
    def __init__(self, traveler_id: str, traveler_name: str = "", skill: str = ""):
        self.traveler_id = traveler_id
        self.traveler_name = traveler_name or traveler_id
        self.skill = skill
        
        self.host = config.NETWORK_CONFIG["host"]
        self.base_port = config.NETWORK_CONFIG["base_port"]
        
        self.mission_data: List[Dict] = []
        self.status = "ready"
        
        logger.info(f"初始化旅行家: {self.traveler_name} (ID: {traveler_id}, 技能: {skill})")
    
    def visit_city(self, city_name: str, city_port: int) -> Dict:
        """访问城市服务器"""
        start_time = time.time()
        
        try:
            logger.info(f"{self.traveler_name} 正在前往 {city_name} (端口: {city_port})")
            
            with socket_context(self.host, city_port, 
                              config.NETWORK_CONFIG["timeout"]["socket_connect"]) as sock:
                sock.connect((self.host, city_port))
                
                request = {
                    "action": "get_city_data",
                    "traveler_id": self.traveler_id,
                    "traveler_name": self.traveler_name,
                    "skill": self.skill,
                    "timestamp": start_time,
                }
                
                request_json = json.dumps(request, ensure_ascii=False)
                sock.send(request_json.encode('utf-8'))
                
                response_data = sock.recv(config.NETWORK_CONFIG["buffer_size"])
                
                if not response_data:
                    raise ValueError("收到空响应")
                
                response = json.loads(response_data.decode('utf-8'))
                duration = time.time() - start_time
                
                result = {
                    "city_name": city_name,
                    "city_port": city_port,
                    "status": "success",
                    "data": response,
                    "duration": round(duration, 3),
                    "timestamp": start_time,
                    "traveler_id": self.traveler_id
                }
                
                logger.info(f"{self.traveler_name} 成功访问 {city_name}，耗时: {duration:.2f}秒")
                return result
                
        except socket.timeout:
            duration = time.time() - start_time
            logger.warning(f"{self.traveler_name} 访问 {city_name} 超时")
            
            return {
                "city_name": city_name,
                "city_port": city_port,
                "status": "timeout",
                "error": "连接超时",
                "duration": round(duration, 3),
                "timestamp": start_time,
                "traveler_id": self.traveler_id
            }
            
        except ConnectionRefusedError:
            duration = time.time() - start_time
            logger.error(f"{self.traveler_name} 无法连接 {city_name} (连接被拒绝)")
            
            return {
                "city_name": city_name,
                "city_port": city_port,
                "status": "connection_refused",
                "error": "连接被拒绝",
                "duration": round(duration, 3),
                "timestamp": start_time,
                "traveler_id": self.traveler_id
            }
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"{self.traveler_name} 访问 {city_name} 时出错: {e}")
            
            return {
                "city_name": city_name,
                "city_port": city_port,
                "status": "error",
                "error": str(e),
                "duration": round(duration, 3),
                "timestamp": start_time,
                "traveler_id": self.traveler_id
            }
    
    def visit_cities_concurrently(self, city_list: List[Tuple[str, int]]) -> List[Dict]:
        """并发访问多个城市"""
        results = []
        max_workers = min(config.MISSION_CONFIG["concurrent_visits"], len(city_list))
        
        logger.info(f"{self.traveler_name} 开始并发访问 {len(city_list)} 个城市，并发数: {max_workers}")
        
        with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix=f"{self.traveler_id}_") as executor:
            future_to_city = {
                executor.submit(self.visit_city, city_name, city_port): (city_name, city_port)
                for city_name, city_port in city_list
            }
            
            with ProgressBar(len(city_list), prefix=f"{self.traveler_name} 进度:", suffix="完成") as progress:
                for future in as_completed(future_to_city):
                    city_name, city_port = future_to_city[future]
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        logger.error(f"访问城市 {city_name} 时发生异常: {e}")
                        results.append({
                            "city_name": city_name,
                            "city_port": city_port,
                            "status": "exception",
                            "error": str(e),
                            "timestamp": time.time(),
                            "traveler_id": self.traveler_id
                        })
                    progress.update(1)
        
        return results
    
    def report_to_base(self, mission_results: List[Dict]) -> bool:
        """向基地报告任务结果"""
        try:
            logger.info(f"{self.traveler_name} 正在向基地报告...")
            
            report = {
                "traveler_id": self.traveler_id,
                "traveler_name": self.traveler_name,
                "mission_data": mission_results,
                "timestamp": time.time(),
                "summary": {
                    "total_cities": len(mission_results),
                    "successful_visits": len([r for r in mission_results if r.get("status") == "success"]),
                    "failed_visits": len([r for r in mission_results if r.get("status") != "success"]),
                    "total_duration": sum(r.get("duration", 0) for r in mission_results),
                    "mission_status": "completed"
                },
                "skill": self.skill
            }
            
            with socket_context(self.host, self.base_port, 
                              config.NETWORK_CONFIG["timeout"]["base_report"]) as sock:
                sock.connect((self.host, self.base_port))
                
                report_json = json.dumps(report, ensure_ascii=False)
                sock.send(report_json.encode('utf-8'))
                
                response_data = sock.recv(1024)
                
                if response_data:
                    response = json.loads(response_data.decode('utf-8'))
                    if response.get("status") == "received":
                        logger.info(f"{self.traveler_name} 报告成功，基地回复: {response.get('message', '')}")
                        return True
                    else:
                        logger.warning(f"{self.traveler_name} 报告失败: {response.get('message', '未知错误')}")
                        return False
                else:
                    logger.error(f"{self.traveler_name} 收到空响应")
                    return False
                    
        except Exception as e:
            logger.error(f"{self.traveler_name} 报告基地时出错: {e}")
            return False
    
    def execute_mission(self, city_assignments: List[Tuple[str, int]]) -> Dict:
        """执行任务"""
        self.status = "on_mission"
        
        # 显示任务开始信息
        banner = create_banner(f"旅行家任务: {self.traveler_name}")
        print_colored(banner, "green", "bold")
        
        print_colored(f"🧳 旅行家: {self.traveler_name}", "cyan")
        print_colored(f"🆔 ID: {self.traveler_id}", "blue")
        print_colored(f"💼 技能: {self.skill}", "yellow")
        print_colored(f"📍 目标城市: {len(city_assignments)} 个", "magenta")
        
        for i, (city_name, port) in enumerate(city_assignments, 1):
            print_colored(f"  {i}. {city_name} (端口: {port})", "white")
        
        logger.info(f"{self.traveler_name} 开始执行任务，将访问 {len(city_assignments)} 个城市")
        
        try:
            # 访问城市（并发）
            mission_results = self.visit_cities_concurrently(city_assignments)
            self.mission_data = mission_results
            
            # 报告给基地
            report_success = self.report_to_base(mission_results)
            
            self.status = "completed" if report_success else "completed_with_errors"
            
            # 显示任务结果
            success_count = len([r for r in mission_results if r.get("status") == "success"])
            total_duration = sum(r.get("duration", 0) for r in mission_results)
            
            print_colored(f"\n✅ 任务完成!", "green", "bold")
            print_colored(f"   成功访问: {success_count}/{len(city_assignments)} 个城市", "green")
            print_colored(f"   总耗时: {total_duration:.2f} 秒", "yellow")
            print_colored(f"   报告状态: {'成功' if report_success else '失败'}", 
                         "green" if report_success else "red")
            
            logger.info(f"{self.traveler_name} 任务完成，成功率: {success_count}/{len(city_assignments)}")
            
            return {
                "traveler_id": self.traveler_id,
                "status": self.status,
                "success_count": success_count,
                "total_cities": len(city_assignments),
                "total_duration": total_duration,
                "report_success": report_success,
                "mission_data": mission_results
            }
            
        except Exception as e:
            self.status = "failed"
            
            logger.error(f"{self.traveler_name} 任务执行失败: {e}")
            print_colored(f"\n❌ 任务失败: {e}", "red", "bold")
            
            return {
                "traveler_id": self.traveler_id,
                "status": "failed",
                "error": str(e)
            }

def run_traveler_mission(traveler_info: Dict, city_assignments: List[Tuple[str, int]]) -> Dict:
    """运行旅行家任务（供多进程调用）"""
    traveler = Traveler(
        traveler_id=traveler_info["id"],
        traveler_name=traveler_info.get("name", traveler_info["id"]),
        skill=traveler_info.get("skill", "")
    )
    
    return traveler.execute_mission(city_assignments)

if __name__ == "__main__":
    # 命令行接口
    import argparse
    
    parser = argparse.ArgumentParser(description="旅行家模块 - Python 3.9版本")
    parser.add_argument("--id", type=str, required=True, help="旅行家ID")
    parser.add_argument("--name", type=str, default="", help="旅行家姓名")
    parser.add_argument("--skill", type=str, default="", help="专业技能")
    parser.add_argument("--cities", type=str, required=True, help="访问城市列表，格式: '城市1:端口1,城市2:端口2'")
    parser.add_argument("--log", type=str, default="../logs/traveler.log", help="日志文件路径")
    
    args = parser.parse_args()
    
    # 设置日志
    logger = setup_logger("traveler", args.log)
    
    # 解析城市列表
    city_list = []
    for city_entry in args.cities.split(','):
        if ':' in city_entry:
            city_name, port_str = city_entry.split(':', 1)
            try:
                port = int(port_str)
                city_list.append((city_name.strip(), port))
            except ValueError:
                logger.error(f"无效的端口: {port_str}")
    
    if not city_list:
        logger.error("没有有效的城市配置")
        sys.exit(1)
    
    # 创建旅行家并执行任务
    traveler_info = {
        "id": args.id,
        "name": args.name or args.id,
        "skill": args.skill
    }
    
    result = run_traveler_mission(traveler_info, city_list)
    
    # 保存结果
    if config.SYSTEM_CONFIG.get("save_reports", True):
        from utils import save_json
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"../reports/traveler_{args.id}_{timestamp}.json"
        save_json(result, filename)
    
    sys.exit(0 if result.get("status") in ["completed", "completed_with_errors"] else 1)
