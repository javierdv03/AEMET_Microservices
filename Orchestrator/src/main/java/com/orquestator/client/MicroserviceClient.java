package com.orquestator.client;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.time.Duration;

@Component
public class MicroserviceClient {
    private final RestClient coreClient;
    private final RestClient geoClient;
    private final RestClient meteoClient;
    private final RestClient demoClient;

    public MicroserviceClient(
            @Value("${services.core.base-url}") String coreUrl,
            @Value("${services.geo.base-url}") String geoUrl,
            @Value("${services.meteo.base-url}") String meteoUrl,
            @Value("${services.demo.base-url}") String demoUrl,
            @Value("${services.http.connect-timeout:2s}") Duration connectTimeout,
            @Value("${services.http.read-timeout:15s}") Duration readTimeout
    ) {
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(connectTimeout);
        requestFactory.setReadTimeout(readTimeout);

        this.coreClient = buildClient(coreUrl, requestFactory);
        this.geoClient = buildClient(geoUrl, requestFactory);
        this.meteoClient = buildClient(meteoUrl, requestFactory);
        this.demoClient = buildClient(demoUrl, requestFactory);
    }

    private static RestClient buildClient(
            String baseUrl,
            SimpleClientHttpRequestFactory requestFactory
    ) {
        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(requestFactory)
                .build();
    }

    public JsonNode getCore(String municipe) {
        return getJson(coreClient, "/" + municipe);
    }

    public JsonNode getGeo(String municipe) {
        return getJson(geoClient, "/" + municipe + "/geo");
    }

    public JsonNode getMeteo(String municipe) {
        return getJson(meteoClient, "/" + municipe + "/meteo");
    }

    public JsonNode getDemo(String municipe) {
        return getJson(demoClient, "/" + municipe + "/demo");
    }

    private JsonNode getJson(RestClient client, String path) {
        JsonNode response = client.get()
                .uri(path)
                .retrieve()
                .body(JsonNode.class);

        if (response == null) {
            throw new RestClientException(
                    "Downstream service returned an empty response for " + path
            );
        }

        return response;
    }
}
