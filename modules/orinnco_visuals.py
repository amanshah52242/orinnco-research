
import streamlit as st


def render_orinnco_hero():

    st.markdown(
        """
        <style>
        .orinnco-hero {
            position: relative;
            overflow: hidden;
            min-height: 310px;
            padding: 35px 28px;
            border: 1px solid rgba(56,189,248,.25);
            border-radius: 22px;
            background:
                radial-gradient(circle at 80% 45%,
                rgba(37,99,235,.20), transparent 35%),
                linear-gradient(120deg,#071426,#101b35,#080f20);
            color: white;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 20px;
            font-family: sans-serif;
        }

        .orinnco-brand {
            position: relative;
            z-index: 2;
        }

        .orinnco-wordmark {
            font-size: clamp(35px,5vw,58px);
            font-weight: 900;
            letter-spacing: 7px;
            background: linear-gradient(90deg,#fff,#38bdf8,#a78bfa);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .orinnco-intelligence {
            color: #38bdf8;
            letter-spacing: 5px;
            font-size: 12px;
            font-weight: 700;
            margin-top: 8px;
        }

        .orinnco-tagline {
            color: #b7c8e8;
            font-size: 14px;
            margin-top: 18px;
            line-height: 1.7;
        }

        .life-cycle {
            width: 205px;
            height: 205px;
            flex-shrink: 0;
            position: relative;
            display: grid;
            place-items: center;
            border: 1px solid rgba(56,189,248,.15);
            border-radius: 50%;
            animation: cycle-glow 4s ease-in-out infinite;
        }

        .life-cycle::before,
        .life-cycle::after {
            content: "";
            position: absolute;
            border-radius: 50%;
            border: 1px dashed rgba(56,189,248,.55);
        }

        .life-cycle::before {
            inset: 12px;
            animation: rotate-cycle 16s linear infinite;
        }

        .life-cycle::after {
            inset: 27px;
            border-color: rgba(167,139,250,.45);
            animation: rotate-cycle 22s linear infinite reverse;
        }

        .cycle-center {
            z-index: 2;
            text-align: center;
            color: #7dd3fc;
            font-size: 12px;
            letter-spacing: 2px;
            font-weight: bold;
        }

        .cycle-stage {
            position: absolute;
            z-index: 3;
            width: 34px;
            height: 34px;
            display: grid;
            place-items: center;
            border-radius: 50%;
            background: #102746;
            border: 1px solid #38bdf8;
            box-shadow: 0 0 13px rgba(56,189,248,.35);
            font-size: 17px;
        }

        .stage-one { top: 0; left: 85px; }
        .stage-two { top: 39px; right: 4px; }
        .stage-three { bottom: 25px; right: 18px; }
        .stage-four { bottom: 25px; left: 18px; }
        .stage-five { top: 39px; left: 4px; }

        @keyframes rotate-cycle {
            to { transform: rotate(360deg); }
        }

        @keyframes cycle-glow {
            0%,100% { box-shadow: 0 0 10px rgba(56,189,248,.08); }
            50% { box-shadow: 0 0 30px rgba(56,189,248,.25); }
        }

        @media(max-width:600px) {
            .orinnco-hero {
                flex-direction: column;
                text-align: center;
            }
        }
        </style>

        <div class="orinnco-hero">

            <div class="orinnco-brand">
                <div class="orinnco-wordmark">ORINNCO</div>

                <div class="orinnco-intelligence">
                    SCIENTIFIC INTELLIGENCE
                </div>

                <div class="orinnco-tagline">
                    RESEARCH BEYOND BOUNDARIES<br>
                    Exploring life. Advancing knowledge.<br>
                    Connecting scientific discovery.
                </div>
            </div>

            <div class="life-cycle">
                <div class="cycle-center">
                    LIFE<br>
                    <span style="font-size:9px">EVOLVES</span>
                </div>

                <div class="cycle-stage stage-one">✦</div>
                <div class="cycle-stage stage-two">👶</div>
                <div class="cycle-stage stage-three">🧒</div>
                <div class="cycle-stage stage-four">🧑</div>
                <div class="cycle-stage stage-five">🧬</div>
            </div>

        </div>
        """,
        unsafe_allow_html=True
    )


def render_science_loader(message="Exploring scientific knowledge..."):

    st.markdown(
        f"""
        <div style="
            padding:24px;
            text-align:center;
            border-radius:16px;
            background:#0b1830;
            border:1px solid rgba(56,189,248,.25);
            color:#dbeafe;
        ">
            <div style="
                font-size:24px;
                font-weight:900;
                letter-spacing:5px;
                color:#38bdf8;
            ">ORINNCO</div>

            <div style="
                font-size:10px;
                letter-spacing:4px;
                color:#a78bfa;
                margin:8px 0 18px;
            ">INTELLIGENCE IN MOTION</div>

            <div style="
                width:48px;
                height:48px;
                margin:auto;
                border:3px solid #243b5c;
                border-top:3px solid #38bdf8;
                border-radius:50%;
                animation: orinnco-spin 1s linear infinite;
            "></div>

            <style>
            @keyframes orinnco-spin {{
                to {{ transform:rotate(360deg); }}
            }}
            </style>

            <div style="margin-top:16px;font-size:13px">
                {message}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
