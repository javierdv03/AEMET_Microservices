package com.orquestator.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

@Configuration
public class ExecutorConfig {

    @Bean(name = "orchestratorExecutor", destroyMethod = "shutdown")
    public ExecutorService orchestratorExecutor() {
        return Executors.newFixedThreadPool(16);
    }
}