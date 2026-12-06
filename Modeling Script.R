setwd("C:/Users/caitlyn jones/OneDrive/personal/Portfolio/NCAA-Volleyball-D1-Champion-Prediction")
seasons_data <- read.csv("2021_2025.csv", header = TRUE, check.names = FALSE)
seasons_data$`% Home RS Games Won`<- as.numeric(sub("%", "", seasons_data$`% Home RS Games Won`))/100
seasons_data$`% Away RS Games Won` <- as.numeric(sub("%", "", seasons_data$`% Away RS Games Won`))/100


#full_model <- glm(Tournament.Wins~RPI + Adj..RPI +Conference+Strength.of.Schedule+Win.Loss..+Total.Sets.Played+X..Home.RS.Games.Won+X..Away.RS.Games.Won+)