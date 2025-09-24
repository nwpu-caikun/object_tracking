import yt_dlp
import os
import subprocess
import sys


class YouTubeDownloader:
    def __init__(self, cookies_file=None):
        """
        初始化下载器
        :param cookies_file: 本地cookies文件路径
        """
        self.cookies_file = cookies_file
        self.ydl_opts = {
            'format': 'bestvideo+bestaudio/best',
            'outtmpl': '%(title)s.%(ext)s',
            'quiet': False,
            'no_warnings': False,
            'ffmpeg_location': self._find_ffmpeg(),  # 自动查找ffmpeg路径
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4',
            }]
        }

        if cookies_file and os.path.exists(cookies_file):
            self.ydl_opts['cookiefile'] = cookies_file

    def _find_ffmpeg(self):
        """自动查找系统上的ffmpeg路径"""
        try:
            # 尝试通过which/where命令查找ffmpeg
            ffmpeg_cmd = 'where' if sys.platform == 'win32' else 'which'
            result = subprocess.run([ffmpeg_cmd, 'ffmpeg'],
                                    capture_output=True,
                                    text=True)
            if result.returncode == 0:
                return result.stdout.strip()

            # 检查常见安装路径
            common_paths = [
                'C:\\Program Files\\ffmpeg-7.1.1-essentials_build\\bin'
            ]
            for path in common_paths:
                if os.path.exists(path):
                    return path

            raise Exception("未找到ffmpeg，请先安装")
        except Exception as e:
            print(f"警告: {str(e)}")
            return None

    def check_ffmpeg(self):
        """检查ffmpeg是否可用"""
        if not self.ydl_opts['ffmpeg_location'] or not os.path.exists(self.ydl_opts['ffmpeg_location']):
            print("\n错误: ffmpeg未正确安装")
            print("请按照以下说明安装ffmpeg:")

            if sys.platform == 'win32':
                print("1. 下载ffmpeg: https://ffmpeg.org/download.html")
                print("2. 解压zip文件")
                print("3. 将bin目录添加到系统PATH环境变量")
                print("4. 重启终端后重试")
            else:
                print("Ubuntu/Debian: sudo apt install ffmpeg")
                print("macOS: brew install ffmpeg")
                print("CentOS/RHEL: sudo yum install epel-release && sudo yum install ffmpeg")

            return False
        return True

    def download_video(self, url):
        """
        下载YouTube视频
        :param url: YouTube视频URL
        """
        if not self.check_ffmpeg():
            return {'status': 'error', 'error': 'ffmpeg未安装'}

        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                return {
                    'status': 'success',
                    'title': info.get('title', ''),
                    'filename': ydl.prepare_filename(info),
                    'duration': info.get('duration', 0),
                    'view_count': info.get('view_count', 0)
                }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }

    def get_video_info(self, url):
        """
        获取视频信息但不下载
        :param url: YouTube视频URL
        """
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return {
                    'status': 'success',
                    'title': info.get('title', ''),
                    'duration': info.get('duration', 0),
                    'view_count': info.get('view_count', 0),
                    'formats': info.get('formats', [])
                }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }


if __name__ == "__main__":
    try:
        downloader = YouTubeDownloader(cookies_file='www.youtube.com_cookies.txt')

        # 测试视频URL
        test_url = "https://www.youtube.com/watch?v=MNn9qKG2UFI"
        print(f"测试URL: {test_url}")

        print("正在获取视频信息...")
        info = downloader.get_video_info(test_url)

        if info['status'] == 'success':
            print(f"\n视频标题: {info['title']}")
            print(f"时长: {info['duration']}秒")
            print(f"观看次数: {info['view_count']}")

            print("\n开始下载视频...")
            result = downloader.download_video(test_url)
            if result['status'] == 'success':
                print(f"\n下载完成! 文件名: {result['filename']}")
            else:
                print(f"\n下载失败: {result['error']}")
        else:
            print(f"\n获取视频信息失败: {info['error']}")
    except KeyboardInterrupt:
        print("\n用户中断操作")
    except Exception as e:
        print(f"\n发生错误: {str(e)}")
