package com.orquestator.controller;

import com.orquestator.service.OrquestatorService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
public class OrquestatorController {
    private final OrquestatorService os;

    public OrquestatorController(OrquestatorService orquestatorService) {
        this.os = orquestatorService;
    }

    @GetMapping("/{municipe}/{type1}/{type2}")
    public Map<String, Object> getMunicipe(
            @PathVariable String municipe,
            @PathVariable String type1,
            @PathVariable String type2
    ) {
        return os.getMunicipe(
                municipe,
                type1,
                type2
        );
    }
}
