"""Body Lens button and popup on the main page. The page itself is a static file on orinnco.com/body:
the 3D body, the moving organs and the camera all run on the visitor's phone, never on this server."""
import streamlit as st

URL = "https://orinnco.com/body/"
OPTIONS = [  # (label, what it does, address)
    ("📷 Open the camera", "Point it at a person, dog, cat, horse or bird. The skeleton or organs appear on the body and follow its posture.", "?m=cam"),
    ("🦴 3D skeleton: every bone", "Tap a bone for its name, shape, work and common problems.", "?m=bones"),
    ("🫁 Organs, muscles, vessels and nerves", "2,600+ named human parts, with anatomy, morphology, physiology and histology.", "?m=organs"),
    ("❤️ Watch the heart pump", "Beating heart and blood moving through arteries and veins, in slow motion too.", "?m=live&k=heart"),
    ("🧪 Hormones: where they come from and go", "Insulin, adrenaline, thyroid and more, from gland to blood to target.", "?m=live&k=hormone"),
    ("🐾 Dog, cat, horse and bird", "Their skeletons and organs in 3D.", "?sp=dog"),
]

CSS = """<style>
.st-key-open_bodylens button { background: linear-gradient(100deg, #be123c, #7c3aed) !important; color: #fff !important;
  border: 1px solid rgba(253,164,175,.5) !important; font-weight: 700 !important; border-radius: 999px !important; white-space: nowrap !important; }
</style>"""


@st.dialog("🦴 Body Lens: see inside the body")
def body_lens_dialog():
    st.caption("What would you like to see? It opens in a new tab and works in English and Hindi.")
    for i, (label, text, query) in enumerate(OPTIONS):
        st.link_button(label, URL + query, type="primary" if i == 0 else "secondary", width="stretch", help=text)
    st.caption("The camera cannot see inside a body. It places a moving teaching model on it. "
               "The video stays on your phone. Not a medical test.")


def render_button():
    st.markdown(CSS, unsafe_allow_html=True)
    if st.button("🦴 Body Lens · 3D body & camera", key="open_bodylens", width="stretch",
                 help="Bones, organs, live heart and hormones in 3D, and a camera that shows the skeleton"):
        body_lens_dialog()
