package com.core.service;

import com.core.model.MunicipeResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.io.InputStream;

@Service
public class MunicipeService {
    private final MunicipeResponse almeria;

    public MunicipeService(ObjectMapper objectMapper) {
        try (InputStream input =
                     new ClassPathResource("data/almeria.json").getInputStream()) {
            this.almeria = objectMapper.readValue(input, MunicipeResponse.class);
        } catch (IOException exception) {
            throw new IllegalStateException(
                    "Could not load or parse data/almeria.json",
                    exception
            );
        }
    }

    public MunicipeResponse getAlmeria() {
        return almeria;
    }
}