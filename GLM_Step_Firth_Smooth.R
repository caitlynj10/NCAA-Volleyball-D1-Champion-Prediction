library(MASS)
setwd("C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction")
seasons_data <- read.csv("2021_2025 RS Data.csv", header = TRUE, check.names = FALSE)

#Pass 1
#training dataset -- 2021-2024
train <-subset(seasons_data, Season != "2025-2026")
#testing dataset -- 2025
test <- subset(seasons_data, Season == "2025-2026")

#glm model
full_model1 <- glm(`Tournament Wins` ~ `RPI`+ `Adj. RPI` +`Strength of Schedule`+`Win-Loss %`+
                    `% Home Games Won`+`% Away Games Won`+ `Attacks` + `Kills`+
                    `Errors`+`Hitting %`+`Assists`+`Ball Handling Errors`+`Solo Blocks`+
                    `Block Assists` + `Blocking Errors`+`Total Blocks`+`Digs`+
                    `OPP Hitting %`+ `Aces`+`Serve Errors`+`Receive Errors`+
                    `Attacks Per Set`+`Kills Per Set`+
                    `Assists Per Set`+`Blocks Per Set`+`Digs Per Set`+`Aces Per Set`
                    +`BHE Per Set`+`Serve Errors Per Set`+ `Receive Errors Per Set`,
                  data = train, family = binomial)
summary(full_model1)

#stepwise model
best_model1 <- step(full_model1, direction = "both")
summary(best_model1)

#firth's logistic regression
library(logistf)
firth_model1 <- logistf(
  `Tournament Wins` ~ RPI + `Strength of Schedule` + `Win-Loss %` + 
    `Blocking Errors` + `OPP Hitting %` + `Kills Per Set` + `Blocks Per Set`,
  data = train
)
summary(firth_model1)

#smooth model
smooth_model1 <- glm(
  `Tournament Wins` ~ RPI + `Strength of Schedule` + `Win-Loss %` + 
    `Blocking Errors` + `OPP Hitting %` + `Kills Per Set` + `Blocks Per Set`,
  data = train,
  family = binomial
)
summary(smooth_model1)


#Predictions

#glm
test$Predicted_Prob <- predict(full_model1, newdata = test, type = "response")
test$Normalized_Prob <- test$Predicted_Prob / sum(test$Predicted_Prob, na.rm = TRUE)
results <- test[order(-test$Normalized_Prob), c("Team", "Conference", "RPI", "Predicted_Prob", "Normalized_Prob")]
head(results)

#stepwise model
test$Predicted_Prob <- predict(best_model1, newdata = test, type = "response")
test$Normalized_Prob <- test$Predicted_Prob / sum(test$Predicted_Prob, na.rm = TRUE)
results <- test[order(-test$Normalized_Prob), c("Team", "Conference", "RPI", "Predicted_Prob", "Normalized_Prob")]
head(results)

#firth's model
test$Predicted_Prob <- predict(firth_model1, newdata = test, type = "response")
test$Normalized_Prob <- test$Predicted_Prob / sum(test$Predicted_Prob)

results <- test[order(-test$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)

#smooth model
test$Predicted_Prob <- predict(smooth_model1, newdata = test, type = "response")
test$Normalized_Prob <- test$Predicted_Prob / sum(test$Predicted_Prob)

results <- test[order(-test$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)


#predict 2026 winner
setwd("C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction/2026-2027")
season_data_2026 <- read.csv("2026 Season Data.csv", header = TRUE, check.names = FALSE)
full_model1 <- glm(`Tournament Wins` ~ `RPI`+ `Adj. RPI` +`Strength of Schedule`+`Win-Loss %`+
                   `Hitting %`+ `Attacks` + `Kills`+
                    `Errors`+`Hitting %`+`Assists`+`Ball Handling Errors`+`Solo Blocks`+
                    `Block Assists` + `Blocking Errors`+`Total Blocks`+`Digs`+
                    `OPP Hitting %`+ `Aces`+`Serve Errors`+`Receive Errors`+
                    `Attacks Per Set`+`Kills Per Set`+
                    `Assists Per Set`+`Blocks Per Set`+`Digs Per Set`+`Aces Per Set`
                  +`BHE Per Set`+`Serve Errors Per Set`+ `Receive Errors Per Set`,
                  data = train, family = binomial)
summary(full_model1)

#GLM
season_data_2026$Predicted_Prob <- predict(full_model1, newdata = season_data_2026, type = "response")
season_data_2026$Normalized_Prob <- season_data_2026$Predicted_Prob / sum(season_data_2026$Predicted_Prob)

results <- season_data_2026[order(-season_data_2026$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)

#stepwise
season_data_2026$Predicted_Prob <- predict(best_model1, newdata = season_data_2026, type = "response")
season_data_2026$Normalized_Prob <- season_data_2026$Predicted_Prob / sum(season_data_2026$Predicted_Prob)

results <- season_data_2026[order(-season_data_2026$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)

#firth
season_data_2026$Predicted_Prob <- predict(firth_model1, newdata = season_data_2026, type = "response")
season_data_2026$Normalized_Prob <- season_data_2026$Predicted_Prob / sum(season_data_2026$Predicted_Prob)

results <- season_data_2026[order(-season_data_2026$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)
#smooth
season_data_2026$Predicted_Prob <- predict(smooth_model1, newdata = season_data_2026, type = "response")
season_data_2026$Normalized_Prob <- season_data_2026$Predicted_Prob / sum(season_data_2026$Predicted_Prob)

results <- season_data_2026[order(-season_data_2026$Normalized_Prob), c("Team", "Conference", "RPI", "Normalized_Prob")]
head(results, 10)

#########################################################################################################

#Pass 2
#training dataset -- 2021-2024
train <-subset(seasons_data, Season != "2025-2026")
#testing dataset -- 2025
test <- subset(seasons_data, Season == "2025-2026")

#GLM
#Remove all regular stats (assists, kills, etc)
full_model2 <- glm(`Tournament Wins` ~ `RPI`+ `Adj. RPI` +`Strength of Schedule`+`Win-Loss %`+
                     `% Home Games Won`+`% Away Games Won`+
                     `Hitting %`+`OPP Hitting %`+ `Attacks Per Set`+`Kills Per Set`+
                     `Assists Per Set`+`Blocks Per Set`+`Digs Per Set`+`Aces Per Set`
                   +`BHE Per Set`+`Serve Errors Per Set`+ `Receive Errors Per Set`,
                   data = train, family = binomial)
summary(full_model2)

#stepwise
best_model2 <- step(full_model2, direction = "both", trace = FALSE)
summary(best_model2)

#firth
#stats for each skill set -- hitting, serving, defense (blocking + digging)
firth_model2 <- logistf(`Tournament Wins` ~ `RPI`+`Strength of Schedule` + `Win-Loss %` + 
                          `OPP Hitting %` +`Hitting %` + `Aces Per Set`+ `Kills Per Set`+`Blocks Per Set`+
                          `Digs Per Set`, data = train)
summary(firth_model2)

#smooth
#per set stats heavy
smooth_model2 <-glm(`Tournament Wins` ~ `RPI`+`Strength of Schedule` + `Win-Loss %` + 
                   `OPP Hitting %` +`Hitting %`+ `Aces Per Set`+ `Kills Per Set`
                    +`Blocks Per Set`+`Digs Per Set`+`Attacks Per Set`+ `Assists Per Set`,
                 data = train, family = binomial)
summary(smooth_model2)

#Predictions

#GLM
test$GLM_Pred <- predict(full_model2, newdata = test, type = "response")
test$GLM_Norm <- test$GLM_Pred / sum(test$GLM_Pred, na.rm = TRUE)
results <- test[order(-test$GLM_Pred), c("Team", "Conference", "RPI", "GLM_Pred", "GLM_Norm")]
head(results,10)

#stepwise
test$Step_Pred <- predict(best_model2, newdata = test, type = "response")
test$Step_Norm <- test$Step_Pred / sum(test$Step_Pred, na.rm = TRUE)
results <- test[order(-test$GLM_Pred), c("Team", "Conference", "RPI", "Step_Pred", "Step_Norm")]
head(results,10)

#firth
test$Firth_Pred <- predict(firth_model2, newdata = test, type = "response")
test$Firth_Norm <- test$Firth_Pred / sum(test$Firth_Pred, na.rm = TRUE)
results <- test[order(-test$Firth_Pred), c("Team", "Conference", "RPI", "Firth_Pred", "Firth_Norm")]
head(results,10)


#smooth
test$Smooth_Pred <- predict(smooth_model2, newdata = test, type = "response")
test$Smooth_Norm <- test$Smooth_Pred / sum(test$Smooth_Prob, na.rm = TRUE)
results <- test[order(-test$Smooth_Pred), c("Team", "Conference", "RPI", "Smooth_Pred", "Smooth_Norm")]
head(results,10)


#predicting 2026 winner
setwd("C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction/2026-2027")
season_data_2026 <- read.csv("2026 Season Data.csv", header = TRUE, check.names = FALSE)
full_model2 <- glm(`Tournament Wins` ~ `RPI`+ `Adj. RPI` +`Strength of Schedule`+`Win-Loss %`+
                     `Hitting %`+ `Attacks` + `Kills`+
                     `Errors`+`Hitting %`+`Assists`+`Ball Handling Errors`+`Solo Blocks`+
                     `Block Assists` + `Blocking Errors`+`Total Blocks`+`Digs`+
                     `OPP Hitting %`+ `Aces`+`Serve Errors`+`Receive Errors`+
                     `Attacks Per Set`+`Kills Per Set`+
                     `Assists Per Set`+`Blocks Per Set`+`Digs Per Set`+`Aces Per Set`
                   +`BHE Per Set`+`Serve Errors Per Set`+ `Receive Errors Per Set`,
                   data = train, family = binomial)
summary(full_model2)

#GLM
season_data_2026$GLM_Pred <- predict(full_model2, newdata = season_data_2026, type = "response")
season_data_2026$GLM_Norm <- season_data_2026$GLM_Pred / sum(season_data_2026$GLM_Pred)

results <- season_data_2026[order(-season_data_2026$GLM_Norm), c("Team", "Conference", "RPI", "GLM_Norm")]
head(results, 10)

#stepwise
season_data_2026$Step_Pred <- predict(best_model2, newdata = season_data_2026, type = "response")
season_data_2026$Step_Norm <- season_data_2026$Step_Pred / sum(season_data_2026$Step_Pred)

results <- season_data_2026[order(-season_data_2026$Step_Norm), c("Team", "Conference", "RPI", "Step_Norm")]
head(results, 10)

#firth
season_data_2026$Firth_Pred <- predict(firth_model2, newdata = season_data_2026, type = "response")
season_data_2026$Firth_Norm <- season_data_2026$Firth_Pred / sum(season_data_2026$Firth_Pred)

results <- season_data_2026[order(-season_data_2026$Firth_Norm), c("Team", "Conference", "RPI", "Firth_Norm")]
head(results, 10)

#smooth
season_data_2026$Smooth_Pred <- predict(smooth_model2, newdata = season_data_2026, type = "response")
season_data_2026$Smooth_Norm <- season_data_2026$Smooth_Pred / sum(season_data_2026$Smooth_Pred)

results <- season_data_2026[order(-season_data_2026$Smooth_Norm), c("Team", "Conference", "RPI", "Smooth_Norm")]
head(results, 10)


#############################################################################################

#Pass 3 -- Defense Heavy
#training dataset -- 2021-2024
train <-subset(seasons_data, Season != "2025-2026")
#testing dataset -- 2025
test <- subset(seasons_data, Season == "2025-2026")

#GLM
full_model3 <- glm(`Tournament Wins` ~ `RPI` + `Strength of Schedule`+ `Total Blocks`+
                     `OPP Hitting %`+`Blocks Per Set`+`Digs Per Set`,
                   data = train, family = binomial)
summary(full_model3)

#stepwise
best_model3 <- step(full_model3, direction = "both")
summary(best_model3)

#firth
firth_model3 <- logistf(`Tournament Wins` ~ RPI + `Total Blocks` + `OPP Hitting %` + 
                          `Blocks Per Set` + `Digs Per Set`, data = train)
summary(firth_model3)

#smooth
smooth_model3 <- glm(`Tournament Wins` ~ `RPI` + `Strength of Schedule`+ `Total Blocks`+
                       `OPP Hitting %`+`Blocks Per Set`+`Digs Per Set`,
                     data = train, family = binomial)
summary(smooth_model3)

#Predictions

#GLM
test$GLM_Pred <- predict(full_model3, newdata = test, type = "response")
test$GLM_Norm <- test$GLM_Pred / sum(test$GLM_Pred, na.rm = TRUE)
results <- test[order(-test$GLM_Pred), c("Team", "Conference", "RPI", "GLM_Pred", "GLM_Norm")]
head(results,10)

#stepwise
test$Step_Pred <- predict(best_model3, newdata = test, type = "response")
test$Step_Norm <- test$Step_Pred / sum(test$Step_Pred, na.rm = TRUE)
results <- test[order(-test$GLM_Pred), c("Team", "Conference", "RPI", "Step_Pred", "Step_Norm")]
head(results,10)

#firth
test$Firth_Pred <- predict(firth_model3, newdata = test, type = "response")
test$Firth_Norm <- test$Firth_Pred / sum(test$Firth_Pred, na.rm = TRUE)
results <- test[order(-test$Firth_Pred), c("Team", "Conference", "RPI", "Firth_Pred", "Firth_Norm")]
head(results,10)


#smooth
test$Smooth_Pred <- predict(smooth_model3, newdata = test, type = "response")
test$Smooth_Norm <- test$Smooth_Pred / sum(test$Smooth_Prob, na.rm = TRUE)
results <- test[order(-test$Smooth_Pred), c("Team", "Conference", "RPI", "Smooth_Pred", "Smooth_Norm")]
head(results,10)

#predicting 2026
setwd("C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction/2026-2027")
season_data_2026 <- read.csv("2026 Season Data.csv", header = TRUE, check.names = FALSE)

#GLM
season_data_2026$GLM_Pred <- predict(full_model3, newdata = season_data_2026, type = "response")
season_data_2026$GLM_Norm <- season_data_2026$GLM_Pred / sum(season_data_2026$GLM_Pred)

results <- season_data_2026[order(-season_data_2026$GLM_Norm), c("Team", "Conference", "RPI", "GLM_Norm")]
head(results, 10)

#stepwise
season_data_2026$Step_Pred <- predict(best_model3, newdata = season_data_2026, type = "response")
season_data_2026$Step_Norm <- season_data_2026$Step_Pred / sum(season_data_2026$Step_Pred)

results <- season_data_2026[order(-season_data_2026$Step_Norm), c("Team", "Conference", "RPI", "Step_Norm")]
head(results, 10)

#firth
season_data_2026$Firth_Pred <- predict(firth_model3, newdata = season_data_2026, type = "response")
season_data_2026$Firth_Norm <- season_data_2026$Firth_Pred / sum(season_data_2026$Firth_Pred)

results <- season_data_2026[order(-season_data_2026$Firth_Norm), c("Team", "Conference", "RPI", "Firth_Norm")]
head(results, 10)

#smooth
season_data_2026$Smooth_Pred <- predict(smooth_model3, newdata = season_data_2026, type = "response")
season_data_2026$Smooth_Norm <- season_data_2026$Smooth_Pred / sum(season_data_2026$Smooth_Pred)

results <- season_data_2026[order(-season_data_2026$Smooth_Norm), c("Team", "Conference", "RPI", "Smooth_Norm")]
head(results, 10)

