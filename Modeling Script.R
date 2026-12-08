library(MASS)
setwd("C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction")
seasons_data <- read.csv("2021_2025.csv", header = TRUE, check.names = FALSE)
#First have to change the values for home and away game wins from text to numbers
seasons_data$`% Home RS Games Won`<- as.numeric(sub("%", "", seasons_data$`% Home RS Games Won`))/100
seasons_data$`% Away RS Games Won` <- as.numeric(sub("%", "", seasons_data$`% Away RS Games Won`))/100

#training dataset -- 2021-2024
train <-subset(seasons_data, Season != "2025-2026")
#testing dataset -- 2025
test <- subset(seasons_data, Season == "2025-2026")

#create glm model with all columns
full_model <- glm(`Tournament Wins` ~ `RPI` +`Strength of Schedule`+`Win-Loss %`+
                    `% Home RS Games Won`+`% Away RS Games Won`+`Hitting %`+
                    `OPP Hitting %`+ `Attacks Per Set`+`Kills Per Set`+
                    `Assists Per Set`+`Blocks Per Set`+`Digs Per Set`+`Aces Per Set`,
                  data = train, family = binomial)
summary(full_model)
best_model <- step(full_model, direction = "both")
summary(best_model)

#ROC Curve and AUC
library(pROC)
predicted_probs <- predict(best_model, type = "response")
roc_curve <- roc(train$`Tournament Wins`, predicted_probs)
par(mar = c(4, 4, 2, 1))
plot(roc_curve, main = "ROC Curve for Tournament Winner Model")
print(auc(roc_curve))

#Optimal threshold
opt_thresh <- as.numeric(coords(roc_curve, "best", ret= "threshold")[1])
print(opt_thresh)

#sensitivity
pred_class <- ifelse(predicted_probs >= opt_thresh, 1, 0)
con_mat <- table(Predicted = pred_class, Actual = train$`Tournament Wins`)
sensitivity <- con_mat["1","1"] / (con_mat["1","1"] + con_mat["0", "1"])
print(sensitivity)

#predict 2025 season winner
test$Predicted_Prob <- predict(best_model, newdata = test, type = "response")
test$Normalized_Prob <- test$Predicted_Prob / sum(test$Predicted_Prob, na.rm = TRUE)
results <- test[order(-test$Normalized_Prob), c("Team", "Conference", "RPI", "Predicted_Prob", "Normalized_Prob")]
head(results)

#firth's logistic regression
install.packages("logistf")
install.packages("mitml", dependencies = TRUE)
library(logistf)
firth_model <- logistf(
  `Tournament Wins` ~ `Strength of Schedule` + `Win-Loss %` +
    `% Home RS Games Won` + `% Away RS Games Won`,
  data = train
)
summary(firth_model)

#predict 2025 season winner using firth's model
test$Predicted_Prob <- predict(firth_model, newdata = test, type = "response")
test$Normalized_Prob <- test$Predicted_Prob / sum(test$Predicted_Prob)

results <- test[order(-test$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)

#smooth model
smooth_model <- glm(
  `Tournament Wins` ~ `Strength of Schedule` + `Win-Loss %` + `Hitting %` + `OPP Hitting %`,
  data = train,
  family = binomial
)
summary(smooth_model)

test$Predicted_Prob <- predict(smooth_model, newdata = test, type = "response")
test$Normalized_Prob <- test$Predicted_Prob / sum(test$Predicted_Prob)

results <- test[order(-test$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)

#predict 2026 winner 
setwd("C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction/2026-2027")
season_data_2026 <- read.csv("2026 Season Data.csv", header = TRUE, check.names = FALSE)
season_data_2026$Predicted_Prob <- predict(smooth_model, newdata = season_data_2026, type = "response")
season_data_2026$Normalized_Prob <- season_data_2026$Predicted_Prob / sum(season_data_2026$Predicted_Prob)

results <- season_data_2026[order(-season_data_2026$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)
