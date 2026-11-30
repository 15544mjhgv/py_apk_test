from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock, mainthread
import requests
import time
import threading

headers = {
    "X-Timestamp": "1796034507778",
    "X-Device-Fp": "d5f369aaca39f037",
    "X-Signature": "bc4eeee729b88aae6193e7f9e60646a839ca9fe70f93941ef98eee5793577664",
    "Authorization": "7bd06bc10fda4c46896dbb90812ff9c8",
    "X-Nonce": "4mbtpnttwlv524aw87my",
    "tenant-id": "1",
    "Content-Type": "application/json;charset=UTF-8",
    "Host": "yh-club.aneapp.cn",
    "Accept": "*/*",
    "User-Agent": "Mozilla/5.0 (Linux; Android 16; 25031PN0DC Build/AP3A.240905.003; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/126.0.6478.71 Mobile Safari/537.36 uni-app",
    "Accept-Encoding": "identity"
}

# ⚠️【重点】这里一定要替换成你Termux里能用的完整url，删掉&...
list_url = "https://yh-club.aneapp.cn/app-api/agt/worker/grab-hall/cursor-page?scope=ALL&gameId=18&pageSize=10&..."
grab_base_url = "https://yh-club.aneapp.cn/app-api/agt/worker/order/grabV5"
fixed_t = "1796034507778"

class MainLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.spacing = 8
        self.padding = 10
        self.is_running = False

        # 关键词输入
        self.add_widget(Label(text="关键词："))
        self.keyword_input = TextInput(hint_text="输入要匹配的标题关键词", size_hint_y=0.08)
        self.add_widget(self.keyword_input)

        # 最低价格
        self.add_widget(Label(text="最低价格："))
        self.price_input = TextInput(hint_text="数字，例如 10.0", size_hint_y=0.08)
        self.add_widget(self.price_input)

        # 黑名单
        self.add_widget(Label(text="黑名单(英文逗号分隔)："))
        self.black_input = TextInput(hint_text="不需要就留空", size_hint_y=0.08)
        self.add_widget(self.black_input)

        # 按钮横向布局（放开始、停止）
        btn_layout = BoxLayout(spacing=10, size_hint_y=0.12)
        self.start_btn = Button(text="开始蹲单")
        self.start_btn.bind(on_press=self.start_task)
        self.stop_btn = Button(text="停止", disabled=True)
        self.stop_btn.bind(on_press=self.stop_task)
        btn_layout.add_widget(self.start_btn)
        btn_layout.add_widget(self.stop_btn)
        self.add_widget(btn_layout)

        # 日志输出框（只读）
        self.add_widget(Label(text="运行日志："))
        self.log_view = TextInput(readonly=True, size_hint_y=0.4)
        self.add_widget(self.log_view)

    @mainthread
    def append_log(self, txt):
        self.log_view.text += txt + "\n"
        # 日志自动滚动到底
        self.log_view.cursor = len(self.log_view.text)

    def start_task(self, instance):
        if self.is_running:
            self.append_log("⚠️ 已经在运行中！")
            return

        keyword = self.keyword_input.text.strip()
        price_str = self.price_input.text.strip()
        black_text = self.black_input.text.strip()

        if not keyword:
            self.append_log("❌ 关键词不能为空！")
            return
        try:
            min_price = float(price_str)
        except ValueError:
            self.append_log("❌ 最低价格不是有效数字！")
            return
        black_list = [w.strip() for w in black_text.split(",") if w.strip()]

        self.is_running = True
        self.start_btn.text = "运行中..."
        self.stop_btn.disabled = False
        self.append_log(f"\n🚀 启动！关键词:{keyword}，最低价格:{min_price}")
        if black_list:
            self.append_log(f"黑名单：{black_list}")
        else:
            self.append_log("无黑名单")

        work_thread = threading.Thread(
            target=self.loop_grab,
            args=(keyword, min_price, black_list),
            daemon=True
        )
        work_thread.start()

    def stop_task(self, instance):
        if self.is_running:
            self.is_running = False
            self.append_log("\n🛑 手动停止蹲单！")
            self.reset_button()

    def loop_grab(self, keyword, min_price, black_list):
        while self.is_running:
            try:
                resp = requests.get(list_url, headers=headers, timeout=10)
                res_data = resp.json()
                if res_data.get("code") != 0:
                    self.append_log("❌ 获取订单列表失败：" + str(res_data))
                    time.sleep(1)
                    continue

                order_list = res_data["data"]["list"]
                self.append_log("\n==== 当前大厅订单 ====")
                for item in order_list:
                    fen = item.get("price", 0)
                    yuan = fen / 100
                    title = item.get("title", "无标题")
                    self.append_log(f"ID:{item['id']} | 标题:{title} | 价格:{yuan:.2f}元")

                target_order = None
                for order in order_list:
                    title = order.get("title", "")
                    fen = order.get("price", 0)
                    yuan = fen / 100

                    in_black = any(bad_word in title for bad_word in black_list)
        
