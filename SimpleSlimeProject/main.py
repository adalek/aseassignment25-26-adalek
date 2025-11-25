from simpleslime import SIM, Population


def main():
    agents = Population(512,512,10)
    sim = SIM(512, 512)
    agents.update(10000,sim)
    
    sim.draw_trails(agents)
    sim.draw_agents(agents)
    sim.save_image("slime.png")
    sim.sim_trails.save("slime_trails.png")


if __name__ == "__main__":
    main()
