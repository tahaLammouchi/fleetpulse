package com.fleetpulse.fleet_api.messaging.config;

import org.springframework.amqp.core.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class RabbitMQTopologyConfig {

    @Value("${fleetpulse.rabbitmq.telemetry.exchange}") private String telemetryExchangeName;
    @Value("${fleetpulse.rabbitmq.telemetry.dlx}") private String telemetryDlxName;
    @Value("${fleetpulse.rabbitmq.telemetry.write-queue}") private String telemetryWriteQueueName;
    @Value("${fleetpulse.rabbitmq.telemetry.write-dlq}") private String telemetryWriteDlqName;

    @Value("${fleetpulse.rabbitmq.anomaly-scores.exchange}") private String anomalyScoresExchangeName;
    @Value("${fleetpulse.rabbitmq.anomaly-scores.dlx}") private String anomalyScoresDlxName;
    @Value("${fleetpulse.rabbitmq.anomaly-scores.write-queue}") private String anomalyScoresWriteQueueName;
    @Value("${fleetpulse.rabbitmq.anomaly-scores.write-dlq}") private String anomalyScoresWriteDlqName;

    // ===== Exchange "telemetry" =====

    @Bean
    public TopicExchange telemetryExchange() {
        return new TopicExchange(telemetryExchangeName, true, false);
    }

    @Bean
    public TopicExchange telemetryDlx() {
        return new TopicExchange(telemetryDlxName, true, false);
    }

    @Bean
    public Queue fleetApiTelemetryWriteQueue() {
        return QueueBuilder.durable(telemetryWriteQueueName)
                .withArgument("x-dead-letter-exchange", telemetryDlxName)
                .withArgument("x-dead-letter-routing-key", telemetryWriteDlqName)
                .build();
    }

    @Bean
    public Queue fleetApiTelemetryWriteDlq() {
        return QueueBuilder.durable(telemetryWriteDlqName).build();
    }

    @Bean
    public Binding fleetApiTelemetryBinding() {
        return BindingBuilder.bind(fleetApiTelemetryWriteQueue())
                .to(telemetryExchange())
                .with("vehicle.*");
    }

    @Bean
    public Binding fleetApiTelemetryDlqBinding() {
        return BindingBuilder.bind(fleetApiTelemetryWriteDlq())
                .to(telemetryDlx())
                .with(telemetryWriteDlqName);
    }

    // ===== Exchange "anomaly.scores" =====

    @Bean
    public TopicExchange anomalyScoresExchange() {
        return new TopicExchange(anomalyScoresExchangeName, true, false);
    }

    @Bean
    public TopicExchange anomalyScoresDlx() {
        return new TopicExchange(anomalyScoresDlxName, true, false);
    }

    @Bean
    public Queue fleetApiScoresWriteQueue() {
        return QueueBuilder.durable(anomalyScoresWriteQueueName)
                .withArgument("x-dead-letter-exchange", anomalyScoresDlxName)
                .withArgument("x-dead-letter-routing-key", anomalyScoresWriteDlqName)
                .build();
    }

    @Bean
    public Queue fleetApiScoresWriteDlq() {
        return QueueBuilder.durable(anomalyScoresWriteDlqName).build();
    }

    @Bean
    public Binding fleetApiScoresBinding() {
        return BindingBuilder.bind(fleetApiScoresWriteQueue())
                .to(anomalyScoresExchange())
                .with("vehicle.*");
    }

    @Bean
    public Binding fleetApiScoresDlqBinding() {
        return BindingBuilder.bind(fleetApiScoresWriteDlq())
                .to(anomalyScoresDlx())
                .with(anomalyScoresWriteDlqName);
    }
}