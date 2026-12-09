package com.orquestator.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.orquestator.client.MicroserviceClient;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ExecutorService;
import java.util.function.Supplier;

@Service
public class OrquestatorService {
    private static final Set<String> ALLOWED_TYPES =
            Set.of("geo", "meteo", "demo");

    private final MicroserviceClient microserviceClient;
    private final ExecutorService executor;

    public OrquestatorService(
            MicroserviceClient microserviceClient,
            @Qualifier("orchestratorExecutor") ExecutorService executor
    ) {
        this.microserviceClient = microserviceClient;
        this.executor = executor;
    }

    public Map<String, Object> getMunicipe(
            String municipe,
            String firstType,
            String secondType
    ) {
        String normalizedMunicipe =
                municipe.toLowerCase(Locale.ROOT);
        String type1 = firstType.toLowerCase(Locale.ROOT);
        String type2 = secondType.toLowerCase(Locale.ROOT);

        if (!normalizedMunicipe.equals("almeria")) {
            throw new ResponseStatusException(
                    HttpStatus.NOT_FOUND,
                    "Unsupported municipe: " + municipe
            );
        }

        validateType(type1);
        validateType(type2);

        if (type1.equals(type2)) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "type1 and type2 must be different"
            );
        }

        // Start the three downstream calls in parallel
        CompletableFuture<JsonNode> coreFuture = CompletableFuture.supplyAsync(
                () -> fetch("Core", () -> microserviceClient.getCore(normalizedMunicipe)),
                executor
        );
        CompletableFuture<JsonNode> type1Future = CompletableFuture.supplyAsync(
                () -> fetchService(type1, normalizedMunicipe),
                executor
        );
        CompletableFuture<JsonNode> type2Future = CompletableFuture.supplyAsync(
                () -> fetchService(type2, normalizedMunicipe),
                executor
        );

        // Wait for the results; insertion order keeps the JSON key order
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("municipe", normalizedMunicipe);
        result.put("core", await(coreFuture));
        result.put(type1, await(type1Future));
        result.put(type2, await(type2Future));

        return result;
    }

    private void validateType(String type) {
        if (!ALLOWED_TYPES.contains(type)) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "Unsupported type '" + type + "'. Allowed types: geo, meteo, demo"
            );
        }
    }

    private JsonNode fetchService(String type, String municipe) {
        return switch (type) {
            case "geo" -> fetch(
                    "Geo",
                    () -> microserviceClient.getGeo(municipe)
            );
            case "meteo" -> fetch(
                    "Meteo",
                    () -> microserviceClient.getMeteo(municipe)
            );
            case "demo" -> fetch(
                    "Demo",
                    () -> microserviceClient.getDemo(municipe)
            );
            default -> throw new IllegalStateException(
                    "Type should have been validated: " + type
            );
        };
    }

    private JsonNode fetch(String serviceName, Supplier<JsonNode> request) {
        try {
            return request.get();
        } catch (RestClientException exception) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY,
                    serviceName + " service request failed",
                    exception
            );
        }
    }

    // join() wraps exceptions in CompletionException; unwrap it so the
    // original ResponseStatusException (502) reaches Spring instead of a 500.
    private JsonNode await(CompletableFuture<JsonNode> future) {
        try {
            return future.join();
        } catch (CompletionException exception) {
            if (exception.getCause() instanceof RuntimeException cause) {
                throw cause;
            }
            throw exception;
        }
    }
}