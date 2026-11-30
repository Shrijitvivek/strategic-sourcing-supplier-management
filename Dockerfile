FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /source
COPY global.json ./
COPY src/Sourcing.Web/Sourcing.Web.csproj src/Sourcing.Web/
RUN dotnet restore src/Sourcing.Web/Sourcing.Web.csproj
COPY src/Sourcing.Web/ src/Sourcing.Web/
RUN dotnet publish src/Sourcing.Web/Sourcing.Web.csproj -c Release -o /out --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY --from=build /out ./
USER app
EXPOSE 8080
ENTRYPOINT ["dotnet", "Sourcing.Web.dll"]
