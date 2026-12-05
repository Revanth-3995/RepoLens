package com.acme.core;

public class JsonCodec implements Codec {
    public JsonCodec() {}

    @Override
    public String encode(String input) {
        return format(input);
    }

    public String encode(String input, boolean pretty) {
        return pretty ? format(input) : input;
    }

    protected String format(String s) {
        return s.trim();
    }
}
