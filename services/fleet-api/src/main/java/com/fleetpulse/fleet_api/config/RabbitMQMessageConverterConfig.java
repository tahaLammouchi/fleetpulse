package com.fleetpulse.fleet_api.config;

import org.springframework.amqp.support.converter.JacksonJsonMessageConverter;
import org.springframework.amqp.support.converter.MessageConverter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.PropertyNamingStrategies;

@Configuration
public class RabbitMQMessageConverterConfig {

    @Bean
    public MessageConverter jsonMessageConverter() {

        JsonMapper jsonMapper = JsonMapper.builder()
                .propertyNamingStrategy(
                        PropertyNamingStrategies.SNAKE_CASE
                )
                .build();

        return new JacksonJsonMessageConverter(jsonMapper);
    }
}