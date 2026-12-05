package com.example.app;

import com.example.core.BaseTask;
import com.example.core.RunnableTask;
import java.util.List;

public class SyncTask extends BaseTask implements RunnableTask {
    public SyncTask() {}

    @Override
    public void execute() {
        log("running");
    }

    public void execute(int retries) {
        execute();
    }
}
