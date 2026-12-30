"""
智赋香江｜A 模块命令行入口（12/19 首轮交付验收工具）

用法示例（无密钥即可运行）：
  python3 -m agent.cli "【虚构】香港邮政通知：您的包裹待缴费，请点击 https://hkpost-demo.invalid/pay"
  python3 -m agent.cli --sample
  echo "今晚回家吃饭吗？" | python3 -m agent.cli --stdin
"""

from __future__ import annotations

import argparse
import sys

from agent.orchestrator import analyze_message

DEFAULT_DEMO_MESSAGE = (
    "【虚构演示】陈先生您好，您的香港邮政包裹因地址不全需补交运费，身份证 A123456(7) "
    "请于今日内点击 https://hkpost-demo.invalid/pay 完成缴费并输入验证码，如有疑问致电 +852 9123 4567。"
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="智赋香江 A 模块 CLI：输入可疑短信，输出经 schemas.py 校验的 9 字段风险 JSON。"
    )
    parser.add_argument("text", nargs="?", help="待分析的可疑消息文字（请使用虚构样本）")
    parser.add_argument("--sample", action="store_true", help="使用内置虚构高风险样例运行演示")
    parser.add_argument("--stdin", action="store_true", help="从标准输入读取消息文本")
    args = parser.parse_args(argv)

    if args.sample:
        input_text = DEFAULT_DEMO_MESSAGE
    elif args.stdin:
        input_text = sys.stdin.read()
    elif args.text is not None:
        input_text = args.text
    else:
        parser.print_help(sys.stderr)
        return 2

    result = analyze_message(input_text)
    print(result.to_json(indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
