package com.acme.app;

import com.acme.core.Codec;
import com.acme.core.JsonCodec;
import java.util.List;
import java.util.ArrayList;

public class Service extends JsonCodec {
    private final JsonCodec delegate;

    public Service(JsonCodec codec) {
        this.delegate = codec;
    }

    public String run(Codec ifaceParam) throws Exception {
        String a = super.encode("raw");
        String b = delegate.encode(a, true);
        String c = delegate.encode(b);
        String d = ifaceParam.encode(c);
        helperPing();
        List<String> items = new ArrayList<>();
        items.add(d);
        System.out.println(c);
        Class.forName("com.acme.core.JsonCodec");
        return c;
    }

    private void helperPing() {
        System.out.println("ping");
    }

    public String runBatch() throws Exception {
        helperPing();
        String x = delegate.encode("batch");
        String y = delegate.encode(x, false);
        return y;
    }

    public static void main(String[] args) throws Exception {
        Service s = new Service(new JsonCodec());
        s.run(new JsonCodec());
        s.runBatch();
    }
}
