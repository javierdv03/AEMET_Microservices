package com.core.controller;

import com.core.model.MunicipeResponse;
import com.core.service.MunicipeService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class MunicipeController {
    private final MunicipeService municipeService;

    public MunicipeController(MunicipeService municipeService) {
        this.municipeService = municipeService;
    }

    @GetMapping("/almeria")
    public MunicipeResponse getAlmeria() {
        return municipeService.getAlmeria();
    }
}