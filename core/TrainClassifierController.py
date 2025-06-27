
import numpy as np
import string
from tensorflow.keras import Sequential
from tensorflow.keras.layers import Input, Embedding, Bidirectional, LSTM, GlobalMaxPooling1D, Dense
from tensorflow.keras import Model


class TrainClassifierController:
    # y_main   ∈ {0,1,2}   ––> Diabetes Management / Technology / Others
    # y_sub    ∈ {0‥5, 0‥4, 0‥2} depending on the chosen main category



    # 1. shared text backbone
    inp = layers.Input(shape=(SEQ_LEN,), name="tokens")
    x = layers.Embedding(MAX_TOKENS, 128)(inp)
    x = layers.Bidirectional(layers.LSTM(96, return_sequences=True))(x)
    x = layers.GlobalMaxPooling1D()(x)

    # 2. main-category head
    main_logits = layers.Dense(3, activation="softmax", name="main_head")(x)

    # 3. sub-category head
    #    Option A: single big subcat softmax (18 classes) + mask-out loss
    #    Option B (cleaner): three separate sub-heads, each conditioned on main
    sub_branches = []
    for i, k in enumerate(["DM", "Tech", "Other"]):
        dense = layers.Dense(64, activation="relu")(x)
        out = layers.Dense(len(subcat_dict[k]), activation="softmax",
                           name=f"sub_{k}")(dense)
        sub_branches.append(out)

    model = Model(inp, [main_logits] + sub_branches)

    model.compile(
        loss=["sparse_categorical_crossentropy"] * 4,
        loss_weights=[1.0, 0.8, 0.8, 0.8],  # tweak if heads dominate
        optimizer="adam",
        metrics=["accuracy"]
    )
